const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:5000").replace(/\/$/, "");

export async function apiFetch(path, options = {}, onSlowServer = null) {
  let timer = null;
  if (onSlowServer) {
    timer = setTimeout(() => onSlowServer(true), 3000);
  }
  try {
    const res = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const isJson = res.headers.get("content-type")?.includes("application/json");
    const data = isJson ? await res.json() : await res.text();
    if (!res.ok) {
      throw new Error(data?.erro || `Erro HTTP ${res.status}`);
    }
    return data;
  } finally {
    if (timer) clearTimeout(timer);
    if (onSlowServer) onSlowServer(false);
  }
}

export function urlRelatorioCsv() {
  return `${API_URL}/api/relatorios/vendas.csv`;
}
