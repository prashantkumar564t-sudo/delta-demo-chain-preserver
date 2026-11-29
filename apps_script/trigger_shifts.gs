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

const SHIFT_HANDLERS = [
  { handler: "triggerShift0530Ist", label: "05:30_IST", hour: 5, minute: 30 },
  { handler: "triggerShift1130Ist", label: "11:30_IST", hour: 11, minute: 30 },
  { handler: "triggerShift1700Ist", label: "17:00_IST", hour: 17, minute: 0 },
  { handler: "triggerShift2330Ist", label: "23:30_IST", hour: 23, minute: 30 }
];

/**
 * Dispatches the GitHub Actions workflow via workflow_dispatch.
 *
 * @param {string} shiftLabel Optional shift label passed to workflow inputs.
 * @param {string} durationMinutes Optional duration in minutes (default "300").
 * @return {Object} Dispatch result summary.
 */
function triggerGitHubShift(shiftLabel, durationMinutes) {
  const props = PropertiesService.getScriptProperties();
  const token = props.getProperty("GITHUB_TOKEN");
  const owner = props.getProperty("GITHUB_OWNER");
  const repo = props.getProperty("GITHUB_REPO");

  if (!token || !owner || !repo) {
    throw new Error(
      "Missing Script Properties: GITHUB_TOKEN, GITHUB_OWNER, and GITHUB_REPO must all be set."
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

  Logger.log(`Dispatching ${WORKFLOW_FILE} for shift=${label}, duration=${duration}m to ${owner}/${repo}`);
  const response = UrlFetchApp.fetch(url, options);
  const statusCode = response.getResponseCode();
  const responseText = response.getContentText();

  if (statusCode === 204) {
    Logger.log(`Dispatched shift=${label} (${duration}m) successfully (HTTP 204).`);
    return { success: true, status: 204, shift_label: label, duration_minutes: duration };
  }

  Logger.log(`Dispatch failed: HTTP ${statusCode} - ${responseText}`);
  throw new Error(`GitHub API Error (${statusCode}): ${responseText}`);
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
 * Idempotently registers all 4 daily Asia/Kolkata triggers:
 * 05:30, 11:30, 17:00, and 23:30 IST.
 */
function setupFourIstTriggers() {
  const handlerNames = SHIFT_HANDLERS.map(function (item) {
    return item.handler;
  });

  const existing = ScriptApp.getProjectTriggers();
  existing.forEach(function (trigger) {
    if (handlerNames.indexOf(trigger.getHandlerFunction()) !== -1) {
      Logger.log(`Deleting existing trigger: ${trigger.getHandlerFunction()} (${trigger.getUniqueId()})`);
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
