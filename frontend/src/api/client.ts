import {
  BaselineRefreshPayload,
  BaselineResponse,
  ScenarioInputs,
  SensitivityResponse,
  SimulationResponse,
} from "../types/simulator";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ??
  "/api/v1";

async function requestJson<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `خطای سرور (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string"
          ? errBody.detail
          : JSON.stringify(errBody.detail);
      }
    } catch {
      // Ignore non-JSON error body
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export async function fetchBaseline(): Promise<BaselineResponse> {
  return requestJson<BaselineResponse>("/symbols/femeli/baseline");
}

export async function refreshBaseline(
  payload: BaselineRefreshPayload
): Promise<BaselineResponse> {
  return requestJson<BaselineResponse>("/baseline/refresh", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function runSimulation(
  inputs: ScenarioInputs,
  signal?: AbortSignal
): Promise<SimulationResponse> {
  return requestJson<SimulationResponse>("/simulate", {
    method: "POST",
    body: JSON.stringify(inputs),
    signal,
  });
}

export async function fetchSensitivity(
  inputs: ScenarioInputs,
  fxStepIrr = 50000,
  lmeStepUsd = 500,
  signal?: AbortSignal
): Promise<SensitivityResponse> {
  return requestJson<SensitivityResponse>("/sensitivity", {
    method: "POST",
    body: JSON.stringify({
      inputs,
      fx_step_irr: fxStepIrr,
      lme_step_usd: lmeStepUsd,
    }),
    signal,
  });
}
