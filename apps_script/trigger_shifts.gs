/**
 * Google Apps Script Shift Dispatcher for delta-demo-chain-preserver.
 *
 * Script Properties required (Project Settings -> Script Properties):
 *   - GITHUB_TOKEN : Fine-grained PAT with Actions (Read & Write) permission
 *   - GITHUB_OWNER : GitHub username or org (e.g., "prashantkumar564t-sudo")
 *   - GITHUB_REPO  : Repository name ("delta-demo-chain-preserver")
 */

const WORKFLOW_FILE = "demo_chain_dispatch.yml";
const SHIFT_DURATION_MINUTES = "300";
const MAX_DISPATCH_RETRIES = 3;
const RETRY_BACKOFF_MS = [2000, 5000];
const SHIFT_WINDOW_TOLERANCE_MIN = 35;

const SHIFT_HANDLERS = [
  { handler: "triggerShift0530Ist", label: "05:30_IST", hour: 5, minute: 30 },
  { handler: "triggerShift1130Ist", label: "11:30_IST", hour: 11, minute: 30 },
  { handler: "triggerShift1700Ist", label: "17:00_IST", hour: 17, minute: 0 },
  { handler: "triggerShift2330Ist", label: "23:30_IST", hour: 23, minute: 30 }
];

/**
 * Resolve the matching IST shift label within +-SHIFT_WINDOW_TOLERANCE_MIN minutes.
 *
 * @param {Date=} now Optional reference Date (defaults to current time).
 * @return {Object|null} Matching shift descriptor or null if outside all windows.
 */
function resolveShiftWindowIst(now) {
  const ref = now || new Date();
  const istParts = Utilities.formatDate(ref, "Asia/Kolkata", "HH:mm").split(":");
  const nowMin = parseInt(istParts[0], 10) * 60 + parseInt(istParts[1], 10);

  for (let i = 0; i < SHIFT_HANDLERS.length; i++) {
    const s = SHIFT_HANDLERS[i];
    const targetMin = s.hour * 60 + s.minute;
    let diff = Math.abs(nowMin - targetMin);
    if (diff > 720) {
      diff = 1440 - diff; // handle midnight wraparound (e.g., 23:30 IST)
    }
    if (diff <= SHIFT_WINDOW_TOLERANCE_MIN) {
      return s;
    }
  }
  return null;
}

/**
 * Dispatches the GitHub Actions workflow via workflow_dispatch with retries on 5xx/429/network errors.
 *
 * @param {string} shiftLabel Optional shift label passed to workflow inputs.
 * @param {string} durationMinutes Optional duration in minutes (default "300").
 * @return {Object} Dispatch result summary.
 */
function triggerGitHubShift(shiftLabel, durationMinutes) {
  const props = PropertiesService.getScriptProperties();
  const token = props.getProperty("GITHUB_PAT") || props.getProperty("GITHUB_TOKEN");
  const owner = props.getProperty("GITHUB_OWNER") || "prashantkumar564t-sudo";
  const repo = props.getProperty("GITHUB_REPO") || "delta-demo-chain-preserver";

  if (!token) {
    throw new Error(
      "Missing Script Property: GITHUB_TOKEN or GITHUB_PAT must be set in Project Settings."
    );
  }

  const label = shiftLabel || "manual_gas";
  const duration = String(durationMinutes || SHIFT_DURATION_MINUTES);
  const url =
    `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${WORKFLOW_FILE}/dispatches`;

  const payload = {
    ref: "main",
    inputs: {
      duration_minutes: duration,
      shift_label: label
    }
  };

  const options = {
    method: "post",
    contentType: "application/json",
    headers: {
      "Authorization": `Bearer ${token}`,
      "Accept": "application/vnd.github.v3+json",
      "User-Agent": "Delta-Demo-Chain-GAS-Dispatcher"
    },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  let lastError = null;
  for (let attempt = 1; attempt <= MAX_DISPATCH_RETRIES; attempt++) {
    const istNow = Utilities.formatDate(new Date(), "Asia/Kolkata", "yyyy-MM-dd HH:mm:ss z");
    Logger.log(
      `[DISPATCH] attempt=${attempt}/${MAX_DISPATCH_RETRIES} | ist=${istNow} | ` +
      `workflow=${WORKFLOW_FILE} | shift=${label} | duration=${duration}m | repo=${owner}/${repo}`
    );
    try {
      const response = UrlFetchApp.fetch(url, options);
      const statusCode = response.getResponseCode();
      const responseText = response.getContentText();

      if (statusCode === 204) {
        Logger.log(`[OK] Dispatched shift=${label} (${duration}m) on attempt ${attempt} (HTTP 204).`);
        return { success: true, status: 204, attempt: attempt, shift_label: label, duration_minutes: duration };
      }

      lastError = `HTTP ${statusCode} - ${responseText}`;
      console.error(`[ERR] Dispatch attempt ${attempt} failed: ${lastError}`);
      const isRetryable = statusCode === 429 || statusCode >= 500;
      if (!isRetryable || attempt === MAX_DISPATCH_RETRIES) {
        throw new Error(`GitHub API Error (${statusCode}): ${responseText}`);
      }
    } catch (err) {
      lastError = err && err.message ? err.message : String(err);
      console.error(`[ERR] Dispatch exception on attempt ${attempt}: ${lastError}`);
      if (attempt === MAX_DISPATCH_RETRIES) {
        throw err;
      }
    }
    Utilities.sleep(RETRY_BACKOFF_MS[Math.min(attempt - 1, RETRY_BACKOFF_MS.length - 1)]);
  }
  throw new Error(`GitHub dispatch exhausted retries: ${lastError}`);
}

/**
 * Triggers a 2-minute end-to-end smoke test directly from the Apps Script editor.
 */
function testTwoMinuteSmokeRun() {
  return triggerGitHubShift("smoke_test_2m", "2");
}

function triggerShift0530Ist() {
  return triggerGitHubShift("05:30_IST");
}

function triggerShift1130Ist() {
  return triggerGitHubShift("11:30_IST");
}

function triggerShift1700Ist() {
  return triggerGitHubShift("17:00_IST");
}

function triggerShift2330Ist() {
  return triggerGitHubShift("23:30_IST");
}

/**
 * Tolerant window dispatcher: resolves the matching IST shift (+-35m) and dispatches it.
 */
function dispatchCurrentIstShiftIfInWindow() {
  const shift = resolveShiftWindowIst(new Date());
  if (!shift) {
    const istNow = Utilities.formatDate(new Date(), "Asia/Kolkata", "yyyy-MM-dd HH:mm:ss z");
    Logger.log(`[SKIP] ${istNow} is outside all 4 shift windows (+-${SHIFT_WINDOW_TOLERANCE_MIN}m).`);
    return { skipped: true, ist: istNow };
  }
  return triggerGitHubShift(shift.label, SHIFT_DURATION_MINUTES);
}

/**
 * Idempotently registers all 4 daily Asia/Kolkata triggers:
 * 05:30, 11:30, 17:00, and 23:30 IST.
 */
function setupFourIstTriggers() {
  const handlerNames = SHIFT_HANDLERS.map(function (item) {
    return item.handler;
  });

  const existing = ScriptApp.getProjectTriggers();
  existing.forEach(function (trigger) {
    const fn = trigger.getHandlerFunction();
    if (handlerNames.indexOf(fn) !== -1 || fn.indexOf("triggerShift") !== -1) {
      Logger.log(`Deleting existing trigger: ${fn} (${trigger.getUniqueId()})`);
      ScriptApp.deleteTrigger(trigger);
    }
  });

  const createdIds = [];
  SHIFT_HANDLERS.forEach(function (shift) {
    const trig = ScriptApp.newTrigger(shift.handler)
      .timeBased()
      .everyDays(1)
      .atHour(shift.hour)
      .nearMinute(shift.minute)
      .inTimezone("Asia/Kolkata")
      .create();
    Logger.log(`Registered ${shift.label} -> ${shift.handler} (${trig.getUniqueId()})`);
    createdIds.push({ shift: shift.label, id: trig.getUniqueId() });
  });

  return createdIds;
}

function setupFourShiftTriggers() {
  return setupFourIstTriggers();
}
