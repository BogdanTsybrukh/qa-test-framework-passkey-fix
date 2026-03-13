import { check } from "k6";
import exec from "k6/execution";
import http from "k6/http";
import { Counter, Rate, Trend } from "k6/metrics";

const ADAPTER_BASE_URL = __ENV.ADAPTER_BASE_URL || "http://localhost:8000";
const CASES_FILE = __ENV.CASES_FILE || "../cases/pack-a.json";
const SCENARIO = (__ENV.SCENARIO || "baseline").toLowerCase();
const PAYLOAD_MODE_DEFAULT = (__ENV.PAYLOAD_MODE || "prompt").toLowerCase();
const CONCURRENCY_LEVELS = (__ENV.CONCURRENCY_LEVELS || "1,2,5,10,20")
	.split(",")
	.map((c) => Number(c.trim()))
	.filter((c) => !Number.isNaN(c) && c > 0);
const DURATION_PER_STAGE = Number(__ENV.STAGE_DURATION_SECONDS || 420);
const BASELINE_REPEAT = Number(__ENV.BASELINE_REPEAT || 1);
const JUDGE_EVERY_N = Number(__ENV.JUDGE_EVERY_N || 1);
const REPORT_EVERY_N = Number(__ENV.REPORT_EVERY_N || 0);
const EXPECT_REPORT_OK =
	(__ENV.EXPECT_REPORT_OK || "false").toLowerCase() === "true";
const CASE_IDS = (__ENV.CASE_IDS || "")
	.split(",")
	.map((id) => id.trim())
	.filter(Boolean);
const CASE_TAGS = (__ENV.CASE_TAGS || "")
	.split(",")
	.map((tag) => tag.trim())
	.filter(Boolean);

const LATENCY = new Trend("latency_ms", true);
const SUCCESS_RATE = new Rate("success_rate");
const ERROR_COUNT = new Counter("error_count");
const REPORT_FAIL_COUNT = new Counter("report_fail_count");
const REPORT_OK_RATE = new Rate("report_ok_rate");
const JUDGE_SCORE = new Trend("judge_score", true);
const JUDGE_PASS_RATE = new Rate("judge_pass_rate");
const JUDGE_ERROR_COUNT = new Counter("judge_error_count");

function safeJson(res) {
	try {
		return res.json();
	} catch (_) {
		return null;
	}
}

function loadCases() {
	const raw = open(CASES_FILE);
	const parsed = JSON.parse(raw);
	const defaults = parsed.defaults || {};
	let cases = parsed.cases || [];
	if (CASE_IDS.length > 0) {
		cases = cases.filter((entry) => CASE_IDS.includes(entry.id));
	}
	if (CASE_TAGS.length > 0) {
		cases = cases.filter((entry) =>
			(entry.tags || []).some((tag) => CASE_TAGS.includes(tag)),
		);
	}
	if (cases.length === 0) {
		throw new Error(
			"No cases selected. Check CASES_FILE, CASE_IDS, CASE_TAGS.",
		);
	}
	return { defaults, cases };
}

function iterationOrdinal() {
	if (exec?.instance && typeof exec.instance.iterationInInstance === "number") {
		return exec.instance.iterationInInstance;
	}
	return __ITER;
}

function buildStages() {
	return CONCURRENCY_LEVELS.map((vus) => ({
		target: vus,
		duration: `${DURATION_PER_STAGE}s`,
	}));
}

function resolveWorkflowUuid(entry, defaults) {
	const envKey = entry.workflow_uuid_env || defaults.workflow_uuid_env;
	if (envKey && __ENV[envKey]) {
		return __ENV[envKey];
	}
	return entry.workflow_uuid || defaults.workflow_uuid || null;
}

function getByPath(obj, path) {
	if (!path) {
		return obj;
	}
	return path.split(".").reduce((acc, key) => {
		if (acc === null || acc === undefined) {
			return undefined;
		}
		if (key === "") {
			return acc;
		}
		if (Object.hasOwn(acc, key)) {
			return acc[key];
		}
		const index = Number(key);
		if (!Number.isNaN(index) && Array.isArray(acc)) {
			return acc[index];
		}
		return undefined;
	}, obj);
}

const { defaults, cases } = loadCases();

export const options = {
	discardResponseBodies: false,
	thresholds: {
		latency_ms: ["p(95)<60000"],
		success_rate: ["rate>0.90"],
		error_count: ["count<5"],
	},
	scenarios: {},
};

if (EXPECT_REPORT_OK) {
	options.thresholds.report_ok_rate = ["rate==1"];
}

if (SCENARIO === "load") {
	options.scenarios.load_sweep = {
		executor: "ramping-vus",
		stages: buildStages(),
		gracefulStop: "10s",
	};
} else if (SCENARIO === "smoke") {
	options.scenarios.smoke = {
		executor: "per-vu-iterations",
		vus: 1,
		iterations: Number(__ENV.SMOKE_ITERATIONS || 2),
	};
} else {
	options.scenarios.baseline = {
		executor: "per-vu-iterations",
		vus: 1,
		iterations: cases.length * Math.max(1, BASELINE_REPEAT),
	};
}

export default function () {
	const iter = iterationOrdinal();
	const entry = cases[iter % cases.length];
	const workflowUuid = resolveWorkflowUuid(entry, defaults);
	const payloadMode = (
		entry.payload_mode ||
		defaults.payload_mode ||
		PAYLOAD_MODE_DEFAULT
	).toLowerCase();
	const prompt = entry.prompt;
	const redact = entry.redact;
	const requestReportDefault =
		entry.request_report ?? defaults.request_report ?? false;
	const requestReport =
		REPORT_EVERY_N > 0
			? (iter + 1) % REPORT_EVERY_N === 0
			: requestReportDefault;

	const metadata = {
		scenario: SCENARIO,
		caseId: entry.id,
		pack: entry.pack || defaults.pack,
		iteration: iter,
	};

	const payload =
		payloadMode === "redact"
			? JSON.stringify({
					redact: redact || (prompt ? [prompt] : []),
					metadata,
					request_report: requestReport,
					workflow_uuid: workflowUuid,
				})
			: JSON.stringify({
					prompt,
					metadata,
					request_report: requestReport,
					workflow_uuid: workflowUuid,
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

	if (EXPECT_REPORT_OK && requestReport) {
		if (reportOk !== true) {
			REPORT_FAIL_COUNT.add(1);
			REPORT_OK_RATE.add(0);
			console.error(
				`report creation failed: case=${entry.id} iter=${iter} status=${res.status} report_ok=${reportOk} report_error=${reportError} body=${res.body}`,
			);
		} else {
			REPORT_OK_RATE.add(1);
		}
	}

	const ok = check(res, {
		"status is 200": (r) => r.status === 200,
		"latency recorded": () => latencyMs !== undefined,
		"report ok when expected": () =>
			!EXPECT_REPORT_OK || !requestReport || reportOk === true,
	});

	SUCCESS_RATE.add(ok);
	if (!ok) {
		ERROR_COUNT.add(1);
		return;
	}

	LATENCY.add(latencyMs, { case: entry.id });

	const judgeConfig = entry.judge || defaults.judge || {};
	const judgeEnabled = judgeConfig.enabled !== false;
	const judgeEveryN = Math.max(1, JUDGE_EVERY_N || 1);
	const shouldJudge =
		judgeEnabled && (SCENARIO !== "load" || (iter + 1) % judgeEveryN === 0);

	if (!shouldJudge) {
		return;
	}

	const expectedOutput = entry.expected_output || "";
	if (!expectedOutput) {
		JUDGE_ERROR_COUNT.add(1);
		console.error(`missing expected_output for case ${entry.id}`);
		return;
	}

	const responsePayload = bodyJson ? bodyJson.response : null;
	const responsePath = entry.response_path || defaults.response_path;
	const actualValue = getByPath(responsePayload, responsePath);
	const actualOutput =
		actualValue === undefined
			? JSON.stringify(responsePayload)
			: typeof actualValue === "string"
				? actualValue
				: JSON.stringify(actualValue);

	const judgePayload = JSON.stringify({
		input: prompt,
		expected_output: expectedOutput,
		actual_output: actualOutput,
		case_id: entry.id,
		pack: entry.pack || defaults.pack,
		iteration: iter,
		threshold: judgeConfig.threshold,
		model: judgeConfig.model,
		criteria: judgeConfig.criteria,
		evaluation_steps: judgeConfig.evaluation_steps,
	});

	const judgeRes = http.post(`${ADAPTER_BASE_URL}/judge`, judgePayload, {
		headers,
	});
	const judgeJson = safeJson(judgeRes);
	const judgeOk = check(judgeRes, {
		"judge status is 200": (r) => r.status === 200,
	});

	if (!judgeOk || !judgeJson) {
		JUDGE_ERROR_COUNT.add(1);
		return;
	}

	const passed = Boolean(judgeJson.passed);
	JUDGE_PASS_RATE.add(passed ? 1 : 0, { case: entry.id });
	JUDGE_SCORE.add(judgeJson.score || 0, { case: entry.id });
	if (!passed) {
		console.error(
			`judge failed: case=${entry.id} score=${judgeJson.score} threshold=${judgeConfig.threshold || ""} reason=${judgeJson.reason || ""}`,
		);
	}
}
