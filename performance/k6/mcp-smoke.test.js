import { check } from "k6";
import http from "k6/http";
import { Counter, Rate } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const PROMPT_TEXT = __ENV.PROMPT_TEXT || "How many vac days has Norawan?";
const PROMPT_SIZE = Number(__ENV.PROMPT_SIZE || 0);
const PAYLOAD_MODE = (__ENV.PAYLOAD_MODE || "prompt").toLowerCase();
const JUDGE_ENABLED = (__ENV.JUDGE_ENABLED || "true").toLowerCase() === "true";
const JUDGE_BASE_URL = __ENV.JUDGE_BASE_URL || ADAPTER_BASE_URL;
const JUDGE_THRESHOLD = Number(__ENV.JUDGE_THRESHOLD || 0.7);
const JUDGE_MODEL = __ENV.JUDGE_MODEL || null;
const EXPECTED_OUTPUT =
	__ENV.EXPECTED_OUTPUT ||
	"Norawan has 19 vacation days available. Breakdown: beginning year balance 15 days, carry over 4 days, leave taken 4 days, balance approved 15 days, balance included pending 19 days.";
const EXPECT_REPORT_OK =
	(__ENV.EXPECT_REPORT_OK || "false").toLowerCase() === "true";
const REPORT_FAIL_COUNT = new Counter("report_fail_count");
const REPORT_OK_RATE = new Rate("report_ok_rate");
const JUDGE_FAIL_COUNT = new Counter("judge_fail_count");
const JUDGE_OK_RATE = new Rate("judge_ok_rate");

function safeJson(res) {
	try {
		return res.json();
	} catch (_) {
		return null;
	}
}

export const options = {
	vus: 1,
	iterations: Number(__ENV.ITERATIONS || 2),
	thresholds: EXPECT_REPORT_OK
		? { checks: ["rate==1"], report_ok_rate: ["rate==1"] }
		: undefined,
};

function buildPrompt(promptText, targetSize) {
	if (!targetSize || targetSize <= promptText.length) {
		return promptText;
	}
	const filler = " MCP smoke filler.";
	const needed = targetSize - promptText.length;
	const repeat = Math.ceil(needed / filler.length);
	return `${promptText} ${filler.repeat(repeat)}`.slice(0, targetSize);
}

export default function () {
	const prompt = buildPrompt(PROMPT_TEXT, PROMPT_SIZE);
	const metadata = { scenario: "mcp-smoke", iteration: __ITER };
	const payload =
		PAYLOAD_MODE === "redact"
			? JSON.stringify({ redact: [prompt], metadata })
			: JSON.stringify({ prompt, metadata });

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
	let actualOutput = null;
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
	if (bodyJson?.response && typeof bodyJson.response.output === "string") {
		actualOutput = bodyJson.response.output;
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

	let judgePassed = null;
	let judgeReason = null;
	if (JUDGE_ENABLED) {
		if (!actualOutput) {
			judgePassed = false;
			judgeReason = "missing response.output from adapter";
		} else {
			const judgePayload = JSON.stringify({
				input: PROMPT_TEXT,
				expected_output: EXPECTED_OUTPUT,
				actual_output: actualOutput,
				threshold: JUDGE_THRESHOLD,
				model: JUDGE_MODEL,
			});
			const judgeRes = http.post(`${JUDGE_BASE_URL}/judge`, judgePayload, {
				headers: { "Content-Type": "application/json" },
				timeout: "120s",
			});
			const judgeJson = safeJson(judgeRes);
			if (judgeJson && typeof judgeJson.passed === "boolean") {
				judgePassed = judgeJson.passed;
				judgeReason = judgeJson.reason;
			} else {
				judgePassed = false;
				judgeReason = `judge error status=${judgeRes.status} body=${judgeRes.body}`;
			}
		}

		if (judgePassed) {
			JUDGE_OK_RATE.add(1);
		} else {
			JUDGE_FAIL_COUNT.add(1);
			JUDGE_OK_RATE.add(0);
			console.error(
				`judge failed: iter=${__ITER} reason=${judgeReason || "unknown"}`,
			);
		}
	}

	check(res, {
		"status is 200": (r) => r.status === 200,
		"report ok when expected": () => !EXPECT_REPORT_OK || reportOk === true,
		"judge passed": () => !JUDGE_ENABLED || judgePassed === true,
	});
}
