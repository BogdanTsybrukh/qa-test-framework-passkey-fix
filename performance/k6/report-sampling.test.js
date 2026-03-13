import { check } from "k6";
import exec from "k6/execution";
import http from "k6/http";
import { Counter, Rate, Trend } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const PROMPT_SIZE = Number(__ENV.PROMPT_SIZE || 3000);
const CONCURRENCY_LEVELS = (__ENV.CONCURRENCY_LEVELS || "1,2,5,10,15,20,50,100")
	.split(",")
	.map((c) => Number(c.trim()))
	.filter((c) => !Number.isNaN(c) && c > 0);
const REPORT_EVERY_N = Number(__ENV.REPORT_EVERY_N || 50);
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
const REPORT_REQUEST_RATE = new Rate("report_request_rate");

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
		report_sampling: {
			executor: "ramping-vus",
			stages: buildStages(),
			gracefulStop: "10s",
		},
	},
	thresholds: {
		latency_ms: ["p(95)<60000"],
		"latency_ms{report:enabled}": ["p(95)<60000"],
		success_rate: ["rate>0.90"],
		"success_rate{report:enabled}": ["rate>0.90"],
		"success_rate{report:disabled}": ["rate>0.90"],
		report_request_rate: ["rate>0"], // ensure we exercised at least one report-enabled request
		checks: [{ threshold: CHECKS_THRESHOLD, abortOnFail: ABORT_ON_CHECK_FAIL }],
	},
};

if (EXPECT_REPORT_OK) {
	options.thresholds.report_ok_rate = ["rate==1"];
}

function buildPrompt(tokens) {
	const baseBlock =
		"Report header sampling workload. Measure latency impact when attestation is requested intermittently. ";
	const repetitions = Math.ceil((tokens * 4) / baseBlock.length);
	return Array(repetitions)
		.fill(baseBlock)
		.join("")
		.slice(0, tokens * 4);
}

function iterationOrdinal() {
	// Prefer the global instance iteration counter when available to keep
	// report cadence consistent across VUs.
	if (exec?.instance && typeof exec.instance.iterationInInstance === "number") {
		return exec.instance.iterationInInstance;
	}
	return __ITER;
}

export default function () {
	const prompt = buildPrompt(PROMPT_SIZE);
	const iter = iterationOrdinal();
	const requestReport =
		Number.isFinite(REPORT_EVERY_N) && REPORT_EVERY_N > 0
			? (iter + 1) % REPORT_EVERY_N === 0
			: false;

	const metadata = {
		promptTokens: PROMPT_SIZE,
		scenario: "report_sampling",
		vus: __VU,
		iteration: iter,
		reportEveryN: REPORT_EVERY_N,
		requestReport,
	};

	const payload =
		PAYLOAD_MODE === "redact"
			? JSON.stringify({
					redact: [prompt],
					metadata,
					request_report: requestReport,
				})
			: JSON.stringify({
					prompt,
					metadata,
					request_report: requestReport,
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

	if (requestReport) {
		REPORT_REQUEST_RATE.add(1);
		if (EXPECT_REPORT_OK) {
			if (reportOk !== true) {
				REPORT_FAIL_COUNT.add(1);
				REPORT_OK_RATE.add(0, { report: "enabled" });
				console.error(
					`report creation failed: vu=${__VU} iter=${iter} status=${res.status} report_ok=${reportOk} report_error=${reportError} body=${res.body}`,
				);
			} else {
				REPORT_OK_RATE.add(1, { report: "enabled" });
			}
		}
	} else {
		REPORT_REQUEST_RATE.add(0);
	}

	const ok = check(res, {
		"status is 200": (r) => r.status === 200,
		"latency recorded": () => latencyMs !== undefined,
		"report ok when expected": () =>
			!EXPECT_REPORT_OK || !requestReport || reportOk === true,
	});

	SUCCESS_RATE.add(ok, { report: requestReport ? "enabled" : "disabled" });

	if (!ok) {
		ERROR_COUNT.add(1);
		return;
	}

	LATENCY.add(latencyMs, { report: requestReport ? "enabled" : "disabled" });
}
