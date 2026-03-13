import { check, sleep } from "k6";
import http from "k6/http";
import { Counter, Rate, Trend } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const PROMPT_SIZES = (__ENV.PROMPT_SIZES || "3000,10000,20000,30000")
	.split(",")
	.map((size) => Number(size.trim()))
	.filter((size) => !Number.isNaN(size));
const PAYLOAD_MODE = (__ENV.PAYLOAD_MODE || "prompt").toLowerCase();
const EXPECT_REPORT_OK =
	(__ENV.EXPECT_REPORT_OK || "false").toLowerCase() === "true";
const REPORT_FAIL_COUNT = new Counter("report_fail_count");
const REPORT_OK_RATE = new Rate("report_ok_rate");

const LATENCY = new Trend("latency_ms", true);
const SUCCESS_RATE = new Rate("success_rate");

function safeJson(res) {
	try {
		return res.json();
	} catch (_) {
		return null;
	}
}

export const options = {
	vus: 1,
	iterations: PROMPT_SIZES.length,
	thresholds: {
		latency_ms: ["p(95)<60000"],
		success_rate: ["rate>0.95"],
	},
};

if (EXPECT_REPORT_OK) {
	options.thresholds.report_ok_rate = ["rate==1"];
}

function buildPrompt(tokens) {
	const baseBlock = `
System Prompt:
- Evaluate the prompt handling capabilities of the Llama 3.2 3B model.

Task Instructions:
- Summarise the following dataset characteristics.
- Highlight anomalies and performance bottlenecks.

Task Data:
- Synthetic workload description repeated to reach target token size.
`;
	const repetitions = Math.ceil(tokens / 120); // ~120 tokens per block approximation
	return Array(repetitions)
		.fill(baseBlock)
		.join("\n")
		.slice(0, tokens * 4);
}

export default function () {
	const tokenTarget = PROMPT_SIZES[__ITER];
	const prompt = buildPrompt(tokenTarget);

	const metadata = { promptTokens: tokenTarget, scenario: "latency" };

	const payload =
		PAYLOAD_MODE === "redact"
			? JSON.stringify({ redact: [prompt], metadata })
			: JSON.stringify({ prompt, metadata });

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
				`report creation failed: iter=${__ITER} status=${res.status} report_ok=${reportOk} report_error=${reportError} body=${res.body}`,
			);
		} else {
			REPORT_OK_RATE.add(1);
		}
	}

	const ok = check(res, {
		"status is 200": (r) => r.status === 200,
		"latency recorded": () => latencyMs !== undefined,
		"report ok when expected": () => !EXPECT_REPORT_OK || reportOk === true,
	});

	SUCCESS_RATE.add(ok);

	if (ok) {
		LATENCY.add(latencyMs);
	}

	// Small pause to avoid overwhelming the adapter when running sequential tests.
	sleep(1);
}
