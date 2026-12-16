// campus-agent 压测：/api/agent/chat，20 并发 × 5 轮
//
// 常用跑法：
//   mock（服务端 LLM_MOCK=1）：
//     k6 run -e VUS=20 -e ITERATIONS=5 tests/load/agent_chat.js
//   真实 LLM 小样本（服务端关闭 LLM_MOCK）：
//     k6 run -e VUS=20 -e ITERATIONS=5 tests/load/agent_chat.js
//
// 每个 VU 有一个固定 session_id（load-<vu>），5 轮共用同一会话。
// 想启用阈值（不达标就退出码非 0）：加 -e ENFORCE_THRESHOLDS=1

import http from 'k6/http';
import { check } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8001';
const VUS = Number(__ENV.VUS || 20);
const ITERATIONS = Number(__ENV.ITERATIONS || 5);

const MESSAGES = [
	'第三周周一有什么课？',
	'三教周三 1-2 节有空教室吗？',
	'三教 201 的灯不亮了，帮我报修',
	'校园卡丢了，有招领吗？',
	'桂林今天天气怎么样？'
];

const http429 = new Counter('http_429');
const tokensTotal = new Counter('tokens_total');
const promptTokens = new Counter('prompt_tokens');
const completionTokens = new Counter('completion_tokens');
const agentDuration = new Trend('agent_chat_duration_ms', true);

export const options = {
	scenarios: {
		agent: {
			executor: 'per-vu-iterations',
			vus: VUS,
			iterations: ITERATIONS,
			maxDuration: '10m'
		}
	},
	summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
	thresholds: __ENV.ENFORCE_THRESHOLDS === '1'
		? { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<2000', 'p(99)<4000'] }
		: {}
};

export default function () {
	// 每个 VU 固定自己的会话；迭代之间换问题（5 轮刚好用完 5 个问题）
	const message = MESSAGES[__ITER % MESSAGES.length];
	const sessionId = `load-${__VU}`;

	const res = http.post(
		`${BASE_URL}/api/agent/chat`,
		JSON.stringify({ message, session_id: sessionId }),
		{
			headers: { 'Content-Type': 'application/json' },
			tags: { endpoint: 'agent_chat' },
			timeout: '180s'
		}
	);

	agentDuration.add(res.timings.duration);
	http429.add(res.status === 429 ? 1 : 0);

	let hasAnswer = false;
	let tokens = 0;
	let promptT = 0;
	let completionT = 0;
	try {
		const data = res.json();
		hasAnswer = !!(data && data.answer);
		if (data) {
			tokens = data.tokens || 0;
			promptT = data.prompt_tokens || 0;
			completionT = data.completion_tokens || 0;
		}
	} catch (e) {
		hasAnswer = false;
	}
	tokensTotal.add(tokens);
	promptTokens.add(promptT);
	completionTokens.add(completionT);

	check(res, {
		'agent 返回 200': (r) => r.status === 200,
		'agent 有 answer': () => hasAnswer
	});
}
