import { check } from "k6";
import http from "k6/http";
import { Counter, Rate, Trend } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const PROMPT_SIZE = Number(__ENV.PROMPT_SIZE || 3000);
const CONCURRENCY_LEVELS = (
	__ENV.CONCURRENCY_LEVELS || "1,2,5,10,15,20,50,100,200"
)
	.split(",")
	.map((c) => Number(c.trim()))
	.filter((c) => !Number.isNaN(c) && c > 0);
const PAYLOAD_MODE = (__ENV.PAYLOAD_MODE || "prompt").toLowerCase();
const EXPECT_REPORT_OK =
	(__ENV.EXPECT_REPORT_OK || "false").toLowerCase() === "true";
const CHECKS_THRESHOLD = __ENV.CHECKS_THRESHOLD || "rate>0.90";
const ABORT_ON_CHECK_FAIL =
	(__ENV.ABORT_ON_CHECK_FAIL || "false").toLowerCase() === "true";

const DURATION_PER_STAGE = Number(__ENV.STAGE_DURATION_SECONDS || 60);

const LATENCY = new Trend("latency_ms", true);
const SUCCESS_RATE = new Rate("success_rate");
const ERROR_COUNT = new Counter("error_count");
const REPORT_FAIL_COUNT = new Counter("report_fail_count");
const REPORT_OK_RATE = new Rate("report_ok_rate");

function safeJson(res) {
	try {
		return res.json();
	} catch (_) {
		return null;
	}
}

function buildStages() {
	return CONCURRENCY_LEVELS.map((vus) => ({
		target: vus,
		duration: `${DURATION_PER_STAGE}s`,
	}));
}

export const options = {
	discardResponseBodies: false,
	scenarios: {
		load_sweep: {
			executor: "ramping-vus",
			stages: buildStages(),
			gracefulStop: "10s",
		},
	},
	thresholds: {
		latency_ms: ["p(95)<60000"],
		success_rate: ["rate>0.90"],
		error_count: ["count<5"],
		checks: [{ threshold: CHECKS_THRESHOLD, abortOnFail: ABORT_ON_CHECK_FAIL }],
	},
};

if (EXPECT_REPORT_OK) {
	options.thresholds.report_ok_rate = ["rate==1"];
}

function buildPrompt(tokens) {
	const baseBlock =
		"Performance workload summary. Investigate latency and throughput impacts under synthetic concurrency. ";
	const repetitions = Math.ceil((tokens * 4) / baseBlock.length);
	return Array(repetitions)
		.fill(baseBlock)
		.join("")
		.slice(0, tokens * 4);
}

export default function () {
	const prompt = buildPrompt(PROMPT_SIZE);

	const commonMeta = {
		promptTokens: PROMPT_SIZE,
		scenario: "load",
		vus: __VU,
		iteration: __ITER,
	};

	const payload =
		PAYLOAD_MODE === "redact"
			? JSON.stringify({
					redact: [prompt],
					metadata: commonMeta,
				})
			: JSON.stringify({
					prompt,
					metadata: commonMeta,
				});

	const headers = { "Content-Type": "application/json" };
	const res = http.post(`${ADAPTER_BASE_URL}/invoke`, payload, { headers });

	const bodyJson = safeJson(res);
	let reportOk = null;
	let reportError = "unknown";
	let latencyMs;
	if (bodyJson && Object.hasOwn(bodyJson, "report_ok")) {
		reportOk = bodyJson.report_ok;
	}
	if (
		bodyJson &&
		Object.hasOwn(bodyJson, "report_error") &&
		bodyJson.report_error
	) {
		reportError = bodyJson.report_error;
	}
	if (bodyJson && Object.hasOwn(bodyJson, "latency_ms")) {
		latencyMs = bodyJson.latency_ms;
	}

	if (EXPECT_REPORT_OK) {
		if (reportOk !== true) {
			REPORT_FAIL_COUNT.add(1);
			REPORT_OK_RATE.add(0);
			console.error(
				`report creation failed: vu=${__VU} iter=${__ITER} status=${res.status} report_ok=${reportOk} report_error=${reportError} body=${res.body}`,
			);
		} else {
			REPORT_OK_RATE.add(1);
		}
	}

	const ok = check(res, {
		"status is 200": (r) => r.status === 200,
		"report ok when expected": () => !EXPECT_REPORT_OK || reportOk === true,
	});

	SUCCESS_RATE.add(ok);

	if (!ok) {
		ERROR_COUNT.add(1);
		return;
	}

	LATENCY.add(latencyMs);
}
