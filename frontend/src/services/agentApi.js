import axios from "axios";

// When REACT_APP_AGENT_URL is unset we fall back to localhost (local dev).
// In the K8s image it is built as "" so axios uses same-origin paths and
// the nginx reverse proxy forwards `/agent/*` to the agent service.
const AGENT_BASE =
  typeof process !== "undefined" && process.env && process.env.REACT_APP_AGENT_URL !== undefined
    ? process.env.REACT_APP_AGENT_URL
    : "http://localhost:8100";

const AgentAPI = axios.create({
  baseURL: AGENT_BASE,
  timeout: 60000,
});

export async function sendAgentQuery(sessionId, query) {
  const { data } = await AgentAPI.post("/agent/query", {
    query,
    session_id: sessionId,
  });
  return data;
}

export async function resetAgentSession(sessionId) {
  await AgentAPI.post(
    `/agent/reset?session_id=${encodeURIComponent(sessionId)}`
  );
}

export default AgentAPI;
