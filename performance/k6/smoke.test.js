import { check } from "k6";
import http from "k6/http";
import { Counter, Rate } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const PROMPT_SIZE = Number(__ENV.PROMPT_SIZE || 3000);
const PAYLOAD_MODE = (__ENV.PAYLOAD_MODE || "prompt").toLowerCase();
const EXPECT_REPORT_OK =
	(__ENV.EXPECT_REPORT_OK || "false").toLowerCase() === "true";
const REPORT_FAIL_COUNT = new Counter("report_fail_count");
const REPORT_OK_RATE = new Rate("report_ok_rate");

function safeJson(res) {
	try {
		return res.json();
	} catch (_) {
		return null;
	}
}

const thresholds = {};
if (EXPECT_REPORT_OK) {
	thresholds.checks = ["rate==1"];
	thresholds.report_ok_rate = ["rate==1"];
}

export const options = {
	vus: 1,
	iterations: Number(__ENV.ITERATIONS || 2),
	thresholds,
};

function buildPrompt(tokens) {
	const base =
		"Smoke test prompt. Validate adapter status responses under light load. ";
	const repeat = Math.ceil((tokens * 4) / base.length);
	return Array(repeat)
		.fill(base)
		.join("")
		.slice(0, tokens * 4);
}

export default function () {
	const prompt = buildPrompt(PROMPT_SIZE);
	const payload =
		PAYLOAD_MODE === "redact"
			? JSON.stringify({
					redact: [prompt],
					metadata: { scenario: "smoke", iteration: __ITER },
				})
			: JSON.stringify({
					prompt,
					metadata: { scenario: "smoke", iteration: __ITER },
				});

	const res = http.post(`${ADAPTER_BASE_URL}/invoke`, payload, {
		headers: { "Content-Type": "application/json" },
		timeout: "120s",
	});

	console.log(
		`iter=${__ITER} status=${res.status} duration_ms=${res.timings.duration} body=${res.body}`,
	);

	const bodyJson = safeJson(res);
	let reportOk = null;
	let reportError = "unknown";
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
	if (EXPECT_REPORT_OK) {
		if (reportOk !== true) {
			REPORT_FAIL_COUNT.add(1);
			REPORT_OK_RATE.add(0);
			console.error(
				`report creation failed: iter=${__ITER} status=${res.status} report_ok=${reportOk} report_error=${reportError} body=${res.body}`,
			);
		} else {
			REPORT_OK_RATE.add(1);
		}
	}

	check(res, {
		"status is 200": (r) => r.status === 200,
		"report ok when expected": () => !EXPECT_REPORT_OK || reportOk === true,
	});
}
