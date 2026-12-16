(function () {
  const apiHost = window.location.hostname || "";
  const isLocalHost =
    window.location.protocol === "file:" ||
    apiHost === "127.0.0.1" ||
    apiHost === "localhost" ||
    /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(apiHost);

  const defaultApiUrl =
    window.location.protocol === "http:" || window.location.protocol === "https:"
      ? `${window.location.origin}/api`
      : "http://127.0.0.1:8000/api";

  const TOKEN_KEY = "medicare_api_token";
  const ROLE_KEY = "medicare_user_role";
  const BASE_KEY = "medicare_api_base";
  const strip = url => String(url).replace(/\/$/, "");

  const candidates = [];
  const addCandidate = url => {
    url = strip(url);
    if (url && !candidates.includes(url)) candidates.push(url);
  };

  if (window.MEDICARE_API_URL) {
    addCandidate(window.MEDICARE_API_URL);
  } else if (isLocalHost) {
    const isBackendPort = window.location.port === "8000";
    if (isBackendPort) {
      addCandidate(defaultApiUrl);
    } else {
      try {
        const cached = sessionStorage.getItem(BASE_KEY) || "";
        if (cached && !/:5500\b/.test(cached)) addCandidate(cached);
      } catch (_) {}
      if (apiHost) addCandidate(`http://${apiHost}:8000/api`);
      addCandidate("http://127.0.0.1:8000/api");
      addCandidate("http://localhost:8000/api");
      addCandidate(defaultApiUrl);
    }
  } else {
    addCandidate(defaultApiUrl);
  }

  let BASE_URL = candidates[0];
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

  class ApiError extends Error {
    constructor(message, status, payload) {
      super(message);
      this.status = status;
      this.payload = payload;
    }
  }

  function errorText(payload) {
    if (!payload) return "";
    if (typeof payload === "string") return payload;
    const lines = [];
    const walk = (value, label) => {
      if (value === null || value === undefined) return;
      if (typeof value === "string") {
        lines.push(
          label && !["non_field_errors", "detail", "error", "message"].includes(label)
            ? `${label.replace(/_/g, " ")}: ${value}`
            : value
        );
        return;
      }
      if (Array.isArray(value)) { value.forEach(v => walk(v, label)); return; }
      if (typeof value === "object") Object.entries(value).forEach(([k, v]) => walk(v, k));
    };
    if (payload.errors) walk(payload.errors);
    if (!lines.length) walk(payload.detail || payload.error || payload.message);
    if (!lines.length && typeof payload === "object") {
      Object.entries(payload).forEach(([k, v]) => {
        if (!["success", "message"].includes(k)) walk(v, k);
      });
    }
    return lines.join(" ");
  }

  async function fetchWithFallback(path, init, isRead) {
    const order = [BASE_URL, ...candidates.filter(base => base !== BASE_URL)];
    let lastError;
    let lastResponse = null;
    for (let round = 0; round < (isRead ? 2 : 1); round++) {
      for (const base of order) {
        try {
          const response = await fetch(`${base}${path}`, init);
          const ctype = (response.headers.get("content-type") || "").toLowerCase();
          const isStaticServerError = response.status === 501 || (response.status === 404 && !ctype.includes("application/json"));
          if (isStaticServerError && order.length > 1) {
            lastResponse = response;
            continue;
          }
          if (base !== BASE_URL) {
            BASE_URL = base;
            if (window.MediCareAPI) window.MediCareAPI.baseUrl = base;
          }
          try { sessionStorage.setItem(BASE_KEY, base); } catch (_) {}
          return response;
        } catch (error) {
          lastError = error;
        }
      }
      if (round === 0 && isRead) await sleep(600);
    }
    if (lastResponse) return lastResponse;
    throw lastError;
  }

  async function explainNetworkFailure() {
    if (!isLocalHost) {
      return "Unable to reach the MediCare server. Please check your connection and try again.";
    }
    const origin = window.location.origin;
    let serverUp = false;
    for (const base of candidates) {
      try { await fetch(`${base}/health/`, { mode: "no-cors", cache: "no-store" }); serverUp = true; break; } catch (_) {}
    }
    if (!serverUp) {
      return `The hospital server is not running (nothing answered at ${candidates.join(" or ")}). ` +
        `Start the backend server and reload this page.`;
    }
    return `The hospital server is running, but the browser blocked the request from ${origin} (CORS/host setting).`;
  }

  function loginPathForCurrentPage() {
    const p = location.pathname;
    if (/\/(portal|doctor|patient|pages)\//.test(p)) return "../pages/login.html";
    return "pages/login.html";
  }

  function dashboardPathForRole(role, fromPagesDir = false) {
    const prefix = fromPagesDir ? "../" : "";
    if (role === "Admin") return `${prefix}portal/dashboard.html`;
    if (role === "Doctor") return `${prefix}doctor/dashboard.html`;
    if (role === "Patient") return `${prefix}patient/dashboard.html`;
    return `${prefix}pages/login.html`;
  }

  async function request(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    const token = localStorage.getItem(TOKEN_KEY);
    if (token && !options.skipAuth) headers.Authorization = `Token ${token}`;

    const init = {
      ...options,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    };
    const isRead = !options.method || options.method === "GET";
    let response;
    try {
      response = await fetchWithFallback(path, init, isRead);
    } catch (_) {
      throw new ApiError(await explainNetworkFailure());
    }

    let payload = null;
    try { payload = await response.json(); } catch (_) { payload = null; }

    if (!response.ok) {
      if ((response.status === 401 || response.status === 403) && !options.skipAuth && !options.noRedirect) {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(ROLE_KEY);
        if (/\/(portal|doctor|patient)\//.test(location.pathname)) {
          location.replace(`${loginPathForCurrentPage()}?expired=1`);
        }
      }
      throw new ApiError(
        errorText(payload) || `Request failed (${response.status} ${response.statusText}).`,
        response.status,
        payload
      );
    }
    return payload;
  }

  function validatePasswordStrength(password, confirmPassword) {
    const errors = [];
    if (!password || password.length < 8) errors.push("at least 8 characters");
    if (!/[A-Z]/.test(password || "")) errors.push("one uppercase letter");
    if (!/[a-z]/.test(password || "")) errors.push("one lowercase letter");
    if (!/\d/.test(password || "")) errors.push("one digit");
    if (!/[^A-Za-z0-9]/.test(password || "")) errors.push("one special character");
    if (confirmPassword !== undefined && password !== confirmPassword) {
      return "Password and confirm password do not match.";
    }
    if (errors.length) {
      return `Password must include ${errors.join(", ")}.`;
    }
    return "";
  }

  window.MediCareAPI = {
    baseUrl: BASE_URL,
    tokenKey: TOKEN_KEY,
    roleKey: ROLE_KEY,
    health() { return fetchWithFallback("/health/", { cache: "no-store" }, true).then(r => r.ok); },
    request,
    async login(email, password) {
      const result = await request("/auth/login/", {
        method: "POST",
        body: { email: String(email || "").trim().toLowerCase(), password },
        skipAuth: true,
      });
      if (!result || !result.token) throw new ApiError("Login succeeded but the server did not return a token.");
      localStorage.setItem(TOKEN_KEY, result.token);
      if (result.role) localStorage.setItem(ROLE_KEY, result.role);
      return result;
    },
    async registerPatient(data) {
      const result = await request("/auth/register/", {
        method: "POST",
        body: data,
        skipAuth: true,
      });
      if (!result || !result.token) throw new ApiError("Registration succeeded but no token was returned.");
      localStorage.setItem(TOKEN_KEY, result.token);
      if (result.role) localStorage.setItem(ROLE_KEY, result.role);
      return result;
    },
    async changePassword(data) {
      const result = await request("/auth/change-password/", {
        method: "POST",
        body: data,
      });
      if (result && result.token) localStorage.setItem(TOKEN_KEY, result.token);
      return result;
    },
    async logout() {
      try { await request("/auth/logout/", { method: "POST", noRedirect: true }); }
      finally {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(ROLE_KEY);
      }
    },
    async currentUser(options = {}) {
      return request("/auth/me/", options);
    },
    get(path, options = {}) { return request(path, options); },
    post(path, body, options = {}) { return request(path, { method: "POST", body: body === undefined ? {} : body, ...options }); },
    patch(path, body, options = {}) { return request(path, { method: "PATCH", body, ...options }); },
    remove(path, options = {}) { return request(path, { method: "DELETE", ...options }); },
    isLoggedIn() { return !!localStorage.getItem(TOKEN_KEY); },
    clearSession() {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(ROLE_KEY);
    },
    loginPath: loginPathForCurrentPage,
    dashboardPathForRole,
    validatePasswordStrength,
    records(result) {
      const data = result && result.data;
      if (Array.isArray(data)) return data;
      if (data && Array.isArray(data.results)) return data.results;
      if (data && typeof data === "object") return [data];
      return [];
    },
    ApiError,
  };
}());
