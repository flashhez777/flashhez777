const CLOUDFLARE_API = "https://api.cloudflare.com/client/v4";
const ACCOUNT_ID_RE = /^[0-9a-f]{32}$/i;

function validateAccountId(value) {
  if (typeof value !== "string" || !ACCOUNT_ID_RE.test(value.trim())) {
    throw new Error("CLOUDFLARE_ACCOUNT_ID must be a 32-character hexadecimal Cloudflare account ID.");
  }
  return value.trim();
}

export async function resolveCloudflareAccountId(options = {}) {
  const explicit = typeof options.accountId === "string" ? options.accountId.trim() : "";
  if (explicit) return validateAccountId(explicit);

  const apiToken = typeof options.apiToken === "string" ? options.apiToken.trim() : "";
  if (!apiToken || apiToken.length > 8192 || /[\u0000-\u001f\u007f]/.test(apiToken)) {
    throw new Error(
      "CLOUDFLARE_API_TOKEN is required for account discovery. Add it as a GitHub Actions secret."
    );
  }

  const fetchImpl = options.fetchImpl || globalThis.fetch;
  if (typeof fetchImpl !== "function") {
    throw new Error("This Node.js runtime does not provide fetch for Cloudflare account discovery.");
  }

  let response;
  try {
    response = await fetchImpl(CLOUDFLARE_API + "/accounts?per_page=50&page=1", {
      method: "GET",
      headers: {
        "Accept": "application/json",
        "Authorization": "Bearer " + apiToken
      },
      redirect: "error",
      signal: AbortSignal.timeout(15000)
    });
  } catch (error) {
    throw new Error(
      "Cloudflare account discovery request failed. Check outbound connectivity and token validity. " +
      (error && error.name === "TimeoutError" ? "The request timed out." : "The request was not completed.")
    );
  }

  if (!response || !response.ok) {
    const status = response && Number.isInteger(response.status) ? response.status : "unknown";
    throw new Error(
      "Cloudflare account discovery returned HTTP " + status +
      ". Check the token and grant Account Settings Read, or set CLOUDFLARE_ACCOUNT_ID explicitly."
    );
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error("Cloudflare account discovery returned invalid JSON.");
  }

  if (!payload || payload.success !== true || !Array.isArray(payload.result)) {
    throw new Error(
      "Cloudflare did not return an account list. Grant Account Settings Read or set CLOUDFLARE_ACCOUNT_ID explicitly."
    );
  }

  const totalCount = Number(payload.result_info && payload.result_info.total_count);
  if ((Number.isFinite(totalCount) && totalCount > 1) || payload.result.length > 1) {
    throw new Error(
      "The Cloudflare token can access multiple accounts. Set CLOUDFLARE_ACCOUNT_ID as a GitHub Actions variable; refusing to guess."
    );
  }
  if (payload.result.length !== 1) {
    throw new Error(
      "No Cloudflare account was returned for this token. Check its account scope or set CLOUDFLARE_ACCOUNT_ID explicitly."
    );
  }

  const account = payload.result[0];
  const id = account && account.id;
  try {
    return validateAccountId(id);
  } catch {
    throw new Error("Cloudflare returned an invalid account identifier.");
  }
}
