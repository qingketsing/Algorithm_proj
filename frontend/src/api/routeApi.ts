import type { GenerateResponse } from '../types';

const BASE_URL = '/api';

export async function fetchGraphData(): Promise<GenerateResponse> {
  const res = await fetch(`${BASE_URL}/generate`, { method: 'POST' });
  if (!res.ok) {
    throw new Error(`生成失败: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function healthCheck(): Promise<boolean> {
  try {
    const res = await fetch(`${BASE_URL}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
