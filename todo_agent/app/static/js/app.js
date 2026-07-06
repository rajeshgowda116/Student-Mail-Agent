const API_ENDPOINTS = {
    tasks: "/tasks",
    settings: "/settings",
    runAgent: "/agent/run",
    completeTask: (taskId) => `/tasks/${taskId}/complete`,
    latestEmails: "/gmail/latest",
    summaries: "/gmail/summaries",
    deleteSummary: (summaryId) => `/gmail/summaries/${summaryId}`,
};

const elements = {
    sidePanel: document.querySelector("#sidePanel"),
    greeting: document.querySelector("#greeting"),
    currentDate: document.querySelector("#currentDate"),
    messageArea: document.querySelector("#messageArea"),
    latestEmailsList: document.querySelector("#latestEmailsList"),
    latestEmailsMeta: document.querySelector("#latestEmailsMeta"),
    priorityTasksList: document.querySelector("#priorityTasksList"),
    priorityTasksMeta: document.querySelector("#priorityTasksMeta"),
    settingsToggleBtn: document.querySelector("#settingsToggleBtn"),
    todayCount: document.querySelector("#todayCount"),
    upcomingCount: document.querySelector("#upcomingCount"),
    overdueCount: document.querySelector("#overdueCount"),
    completedCount: document.querySelector("#completedCount"),
    settingsStatus: document.querySelector("#settingsStatus"),
    gmailSyncEnabled: document.querySelector("#gmailSyncEnabled"),
    gmailSyncInterval: document.querySelector("#gmailSyncInterval"),
    gmailQuery: document.querySelector("#gmailQuery"),
    gmailMarkAsRead: document.querySelector("#gmailMarkAsRead"),
    reminderEnabled: document.querySelector("#reminderEnabled"),
    reminderMinutes: document.querySelector("#reminderMinutes"),
    startupEnabled: document.querySelector("#startupEnabled"),
    darkMode: document.querySelector("#darkMode"),
    displayDuration: document.querySelector("#displayDuration"),
    syncGmailButton: document.querySelector("#syncGmailButton"),
    saveSettingsButton: document.querySelector("#saveSettingsButton"),
    openAppButton: document.querySelector("#openAppButton"),
    refreshButton: document.querySelector("#refreshButton"),
    dismissButton: document.querySelector("#dismissButton"),
};

let tasks = [];
let settings = null;
let isPywebviewReady = false;
let gmailSyncTimerId = null;
let displayTimerId = null;
let isSyncingGmail = false;
let currentView = "dashboard";

document.addEventListener("DOMContentLoaded", () => {
    updateGreeting();
    bindActions();
    fetchSettings();
    fetchTasks();
    fetchLatestEmails();
});

window.addEventListener("pywebviewready", () => {
    isPywebviewReady = true;
});

function bindActions() {
    elements.openAppButton.addEventListener("click", async () => {
        if (await callDesktopApi("open_full_app")) {
            return;
        }

        showMessage("Open App is available in the desktop window.");
    });

    elements.dismissButton.addEventListener("click", async () => {
        if (await callDesktopApi("hide_window")) {
            return;
        }

        elements.sidePanel.classList.add("is-hidden");
    });

    elements.refreshButton.addEventListener("click", () => {
        fetchTasks();
        fetchLatestEmails();
    });

    elements.saveSettingsButton.addEventListener("click", saveSettings);
    elements.syncGmailButton.addEventListener("click", syncGmailNow);
    elements.darkMode.addEventListener("change", () => {
        applyDarkMode(elements.darkMode.checked);
    });

    elements.settingsToggleBtn.addEventListener("click", () => {
        if (currentView === "dashboard") {
            switchView("settings");
        } else {
            switchView("dashboard");
        }
    });
}

function switchView(view) {
    if (view === "settings") {
        document.querySelector("#dashboardView").classList.add("is-hidden");
        document.querySelector(".settings-panel").classList.remove("is-hidden");
        elements.settingsToggleBtn.textContent = "⬅️";
        elements.settingsToggleBtn.setAttribute("aria-label", "Back to Dashboard");
        document.querySelector(".panel-actions").classList.add("is-hidden");
    } else {
        document.querySelector("#dashboardView").classList.remove("is-hidden");
        document.querySelector(".settings-panel").classList.add("is-hidden");
        elements.settingsToggleBtn.textContent = "⚙️";
        elements.settingsToggleBtn.setAttribute("aria-label", "Settings");
        document.querySelector(".panel-actions").classList.remove("is-hidden");
    }
    currentView = view;
}

async function callDesktopApi(methodName) {
    const desktopApi = window.pywebview?.api;

    if (!isPywebviewReady || !desktopApi || typeof desktopApi[methodName] !== "function") {
        return false;
    }

    try {
        await desktopApi[methodName]();
        return true;
    } catch (error) {
        console.error(`Desktop API call failed: ${methodName}`, error);
        return false;
    }
}

async function fetchTasks() {
    showMessage("Loading tasks...");

    try {
        const response = await fetch(API_ENDPOINTS.tasks);
        if (!response.ok) {
            throw new Error(`GET ${API_ENDPOINTS.tasks} failed with ${response.status}`);
        }

        tasks = await response.json();
        renderTasks();
        showMessage("");
    } catch (error) {
        console.error("Unable to load tasks:", error);
        showError("Tasks could not be loaded. Please confirm the FastAPI server is running.");
    }
}

async function fetchSettings() {
    setSettingsStatus("Loading");

    try {
        const response = await fetch(API_ENDPOINTS.settings);
        if (!response.ok) {
            throw new Error(`GET ${API_ENDPOINTS.settings} failed with ${response.status}`);
        }

        settings = await response.json();
        renderSettings(settings);
        applySettings(settings);
        setSettingsStatus("Ready");
    } catch (error) {
        console.error("Unable to load settings:", error);
        setSettingsStatus("Unavailable");
    }
}

async function saveSettings() {
    const payload = collectSettings();
    setSettingsStatus("Saving");

    try {
        const response = await fetch(API_ENDPOINTS.settings, {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(`PATCH ${API_ENDPOINTS.settings} failed with ${response.status}`);
        }

        settings = await response.json();
        renderSettings(settings);
        applySettings(settings);
        setSettingsStatus("Saved");
        setTimeout(() => {
            switchView("dashboard");
        }, 800);
    } catch (error) {
        console.error("Unable to save settings:", error);
        setSettingsStatus("Save failed");
    }
}

async function syncGmailNow() {
    if (isSyncingGmail) {
        return;
    }

    isSyncingGmail = true;
    const originalButtonText = elements.syncGmailButton.textContent;
    elements.syncGmailButton.disabled = true;
    setSettingsStatus("Syncing");
    elements.syncGmailButton.textContent = "Syncing...";
    showMessage("Syncing Gmail now. This can take a few seconds.");

    try {
        const response = await fetch(API_ENDPOINTS.runAgent, {
            method: "POST",
        });

        if (!response.ok) {
            const errorMessage = await readApiError(response);
            throw new Error(errorMessage || `POST ${API_ENDPOINTS.runAgent} failed with ${response.status}`);
        }

        const report = await response.json();
        await fetchTasks();
        await fetchLatestEmails();
        setSettingsStatus(`Synced ${report.processed}`);
        showMessage(syncSummary(report));
    } catch (error) {
        console.error("Unable to sync Gmail:", error);
        setSettingsStatus("Sync failed");
        showError(error.message);
    } finally {
        isSyncingGmail = false;
        elements.syncGmailButton.disabled = false;
        elements.syncGmailButton.textContent = originalButtonText;
    }
}

function syncSummary(report) {
    const parts = [
        `${report.processed} emails checked`,
        `${report.tasks_created} tasks created`,
        `${report.summaries_saved} summaries saved`,
        `${report.duplicates_skipped} duplicates skipped`,
    ];

    if (report.errors.length > 0) {
        parts.push(`${report.errors.length} errors`);
    }

    return parts.join(". ");
}

async function readApiError(response) {
    try {
        const payload = await response.json();
        return payload.detail || payload.message || "";
    } catch (error) {
        return "";
    }
}

function renderSettings(currentSettings) {
    elements.gmailSyncEnabled.checked = currentSettings.gmail_sync_enabled;
    elements.gmailSyncInterval.value = String(currentSettings.gmail_sync_interval_minutes);
    elements.gmailQuery.value = currentSettings.gmail_query || "is:unread";
    elements.gmailMarkAsRead.checked = !!currentSettings.gmail_mark_as_read;
    elements.reminderEnabled.checked = currentSettings.reminder_enabled;
    elements.reminderMinutes.value = String(currentSettings.reminder_minutes_before_due);
    elements.startupEnabled.checked = currentSettings.startup_enabled;
    elements.displayDuration.value = String(currentSettings.display_duration_minutes);
    elements.darkMode.checked = currentSettings.dark_mode;
}

function collectSettings() {
    return {
        gmail_sync_enabled: elements.gmailSyncEnabled.checked,
        gmail_sync_interval_minutes: Number(elements.gmailSyncInterval.value),
        gmail_query: elements.gmailQuery.value || "is:unread",
        gmail_mark_as_read: elements.gmailMarkAsRead.checked,
        reminder_enabled: elements.reminderEnabled.checked,
        reminder_minutes_before_due: Number(elements.reminderMinutes.value),
        startup_enabled: elements.startupEnabled.checked,
        display_duration_minutes: Number(elements.displayDuration.value),
        dark_mode: elements.darkMode.checked,
    };
}

function applySettings(currentSettings) {
    applyDarkMode(currentSettings.dark_mode);
    scheduleGmailSync(currentSettings);
    scheduleDisplayDismiss(currentSettings.display_duration_minutes);
}

function applyDarkMode(enabled) {
    document.body.classList.toggle("dark-mode", enabled);
}

function scheduleGmailSync(currentSettings) {
    if (gmailSyncTimerId) {
        window.clearInterval(gmailSyncTimerId);
        gmailSyncTimerId = null;
    }

    if (!currentSettings.gmail_sync_enabled) {
        return;
    }

    const intervalMs = currentSettings.gmail_sync_interval_minutes * 60 * 1000;
    gmailSyncTimerId = window.setInterval(syncGmailNow, intervalMs);
    syncGmailNow();
}

function scheduleDisplayDismiss(displayDurationMinutes) {
    if (displayTimerId) {
        window.clearTimeout(displayTimerId);
        displayTimerId = null;
    }

    displayTimerId = window.setTimeout(async () => {
        if (await callDesktopApi("hide_window")) {
            return;
        }

        elements.sidePanel.classList.add("is-hidden");
    }, displayDurationMinutes * 60 * 1000);
}

function setSettingsStatus(message) {
    elements.settingsStatus.textContent = message;
}

function renderTasks() {
    const groups = groupTasks(tasks);

    updateStatistics(groups);

    const activeTasks = [
        ...groups.overdue,
        ...groups.today,
        ...groups.noDeadline,
        ...groups.upcoming,
    ];
    renderPriorityTasks(activeTasks);
}

function groupTasks(taskList) {
    const today = startOfDay(new Date());
    const tomorrow = addDays(today, 1);

    const activeTasks = taskList.filter((task) => !task.completed);
    const noDeadlineTasks = activeTasks.filter((task) => !relevantDateValue(task));
    const deadlineTasks = activeTasks.filter((task) => relevantDateValue(task));
    const todayTasks = [];
    const upcomingTasks = [];
    const overdueTasks = [];

    deadlineTasks.forEach((task) => {
        const relevantDate = new Date(relevantDateValue(task));
        const dueDay = startOfDay(relevantDate);

        if (dueDay.getTime() === today.getTime()) {
            todayTasks.push(task);
        } else if (dueDay >= tomorrow) {
            upcomingTasks.push(task);
        } else {
            overdueTasks.push(task);
        }
    });

    return {
        today: todayTasks.sort(compareTasksByUrgency),
        noDeadline: noDeadlineTasks.sort(compareTasksByUrgency),
        upcoming: upcomingTasks.sort(compareTasksByUrgency),
        overdue: overdueTasks.sort(compareTasksByUrgency),
        completed: taskList.filter((task) => task.completed),
    };
}

function compareTasksByUrgency(a, b) {
    const scoreA = Number(a.priority_score || 0);
    const scoreB = Number(b.priority_score || 0);

    if (scoreA !== scoreB) {
        return scoreB - scoreA;
    }

    const dueA = relevantDateValue(a) ? new Date(relevantDateValue(a)).getTime() : Number.MAX_SAFE_INTEGER;
    const dueB = relevantDateValue(b) ? new Date(relevantDateValue(b)).getTime() : Number.MAX_SAFE_INTEGER;

    if (dueA !== dueB) {
        return dueA - dueB;
    }

    return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
}

function relevantDateValue(task) {
    return task.due_date || task.event_date || null;
}

function updateStatistics(groups) {
    elements.todayCount.textContent = groups.today.length + groups.noDeadline.length;
    elements.upcomingCount.textContent = groups.upcoming.length;
    elements.overdueCount.textContent = groups.overdue.length;
    elements.completedCount.textContent = groups.completed.length;
}

function formatTaskDateLabel(task) {
    const dateValue = relevantDateValue(task);
    if (!dateValue) {
        return "No deadline";
    }

    const today = startOfDay(new Date());
    const dueDay = startOfDay(new Date(dateValue));
    const daysDiff = Math.round((dueDay - today) / 86400000);
    const label = task.due_date ? "Due" : "Event";

    if (daysDiff < 0) {
        const daysOverdue = Math.abs(daysDiff);
        const overdueStr = daysOverdue === 1 ? "1 day overdue" : `${daysOverdue} days overdue`;
        return `⚠️ ${label} ${formatDueDate(dateValue)} (${overdueStr})`;
    }

    if (daysDiff === 0) {
        const time = new Date(dateValue).toLocaleTimeString(undefined, {
            hour: "numeric",
            minute: "2-digit",
        });
        return `${label} Today at ${time}`;
    }

    if (daysDiff === 1) {
        return `${label} Tomorrow`;
    }

    if (daysDiff > 1 && daysDiff <= 7) {
        return `${label} in ${daysDiff} days`;
    }

    return `${label} ${new Date(dateValue).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric"
    })}`;
}

function renderPriorityTasks(activeTasks) {
    elements.priorityTasksMeta.textContent = activeTasks.length === 1 ? "1 active" : `${activeTasks.length} active`;

    if (activeTasks.length === 0) {
        elements.priorityTasksList.innerHTML = emptyState("No active tasks.");
        return;
    }

    elements.priorityTasksList.innerHTML = activeTasks.map((task) => {
        const isOverdue = relevantDateValue(task) && new Date(relevantDateValue(task)) < new Date();
        const cardClass = isOverdue ? "task-card overdue" : "task-card";
        const clickAttr = task.source_email_id ? `onclick="openGmailMessage('${task.source_email_id}', event)" style="cursor: pointer;"` : "";
        return `
            <article class="${cardClass}" ${clickAttr}>
                <div class="task-main">
                    <div>
                        <div class="task-title">${getTaskIcon(task)} ${escapeHtml(task.title)}</div>
                        <p class="task-description">${escapeHtml(shortDescription(task.description))}</p>
                        <div class="task-meta">
                            <span class="date-pill">${escapeHtml(formatTaskDateLabel(task))}</span>
                            ${taskTypeBadge(task.task_type)}
                            ${priorityBadge(task.priority, task.priority_score)}
                        </div>
                    </div>
                    <button class="complete-button" type="button" data-task-id="${task.id}" aria-label="Complete ${escapeHtml(task.title)}">✓</button>
                </div>
            </article>
        `;
    }).join("");

    elements.priorityTasksList.querySelectorAll(".complete-button").forEach((button) => {
        button.addEventListener("click", () => completeTask(button.dataset.taskId));
    });
}

async function completeTask(taskId) {
    try {
        const response = await fetch(API_ENDPOINTS.completeTask(taskId), {
            method: "PATCH",
        });

        if (!response.ok) {
            throw new Error(`PATCH complete failed with ${response.status}`);
        }

        await fetchTasks();
    } catch (error) {
        console.error("Unable to complete task:", error);
        showError("This task could not be completed. Please try again.");
    }
}

function updateGreeting() {
    const now = new Date();
    const hour = now.getHours();
    let greeting = "Good Evening";

    if (hour < 12) {
        greeting = "Good Morning";
    } else if (hour < 17) {
        greeting = "Good Afternoon";
    }

    elements.greeting.textContent = greeting;
    elements.currentDate.textContent = now.toLocaleDateString(undefined, {
        weekday: "long",
        month: "short",
        day: "numeric",
    });
}

function formatDueDate(dateValue) {
    return new Date(dateValue).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
    });
}

function formatRelevantTime(task) {
    const label = task.due_date ? "Due" : "Event";
    const time = new Date(relevantDateValue(task)).toLocaleTimeString(undefined, {
        hour: "numeric",
        minute: "2-digit",
    });

    return `${label} ${time}`;
}

function formatDeadlineLabel(task) {
    const today = startOfDay(new Date());
    const dateValue = relevantDateValue(task);
    const dueDay = startOfDay(new Date(dateValue));
    const daysUntilDue = Math.round((dueDay - today) / 86400000);
    const label = task.due_date ? "Due" : "Event";

    if (daysUntilDue === 1) {
        return `${label} Tomorrow`;
    }

    if (daysUntilDue > 1 && daysUntilDue <= 7) {
        return `${label} in ${daysUntilDue} days`;
    }

    return `${label} ${new Date(dateValue).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
    })}`;
}

function overdueLabel(dateValue) {
    const today = startOfDay(new Date());
    const dueDay = startOfDay(new Date(dateValue));
    const daysOverdue = Math.max(1, Math.round((today - dueDay) / 86400000));

    return daysOverdue === 1 ? "1 day overdue" : `${daysOverdue} days overdue`;
}

function getTaskIcon(task) {
    const priority = (task.priority || "medium").toLowerCase();
    if (priority === "critical") {
        return "🔥";
    }
    const typeIcons = {
        assignment: "📝",
        homework: "📚",
        exam: "🎓",
        form: "📋",
        registration: "📌",
        project: "💻",
        lab: "🧪",
        meeting: "👥",
        presentation: "🎤",
        seminar: "🎓",
        placement: "💼",
        internship: "🏢",
        fee: "💳",
        document: "📄",
        general: "✅"
    };
    return typeIcons[(task.task_type || "general").toLowerCase()] || "✅";
}

function priorityBadge(priority, score) {
    const normalized = (priority || "medium").toLowerCase();
    const label = normalized.charAt(0).toUpperCase() + normalized.slice(1);
    const safePriority = ["critical", "high", "medium", "low"].includes(normalized) ? normalized : "medium";
    const scoreStr = score !== undefined && score !== null ? ` (${score})` : "";
    return `<span class="badge priority-${safePriority}">${escapeHtml(label)} Priority${scoreStr}</span>`;
}

function taskTypeBadge(taskType) {
    if (!taskType) {
        return "";
    }

    const label = String(taskType)
        .split("_")
        .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
        .join(" ");

    return `<span class="badge type-badge">${escapeHtml(label)}</span>`;
}

function shortDescription(description) {
    if (!description) {
        return "No description added.";
    }

    return description.length > 88 ? `${description.slice(0, 85)}...` : description;
}

function startOfDay(date) {
    return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function addDays(date, days) {
    const copy = new Date(date);
    copy.setDate(copy.getDate() + days);
    return copy;
}

function emptyState(message) {
    return `<div class="empty-state">${escapeHtml(message)}</div>`;
}

function showMessage(message) {
    elements.messageArea.classList.remove("error");
    elements.messageArea.textContent = message;
}

function showError(message) {
    elements.messageArea.classList.add("error");
    elements.messageArea.textContent = message;
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

window.syncGmailNow = syncGmailNow;

async function fetchEmailSummaries() {
    try {
        const response = await fetch(API_ENDPOINTS.summaries);
        if (!response.ok) {
            throw new Error(`GET ${API_ENDPOINTS.summaries} failed with ${response.status}`);
        }
        const summaries = await response.json();
        renderEmailSummaries(summaries);
    } catch (error) {
        console.error("Unable to load email summaries:", error);
    }
}

async function fetchLatestEmails() {
    try {
        const response = await fetch(API_ENDPOINTS.latestEmails);
        if (!response.ok) {
            const errorMessage = await readApiError(response);
            throw new Error(errorMessage || `GET ${API_ENDPOINTS.latestEmails} failed with ${response.status}`);
        }

        const emails = await response.json();
        renderLatestEmails(emails);
    } catch (error) {
        console.error("Unable to load latest Gmail messages:", error);
        elements.latestEmailsMeta.textContent = "Unavailable";
        elements.latestEmailsList.innerHTML = emptyState(error.message || "Latest Gmail messages could not be loaded.");
    }
}

function renderLatestEmails(emails) {
    elements.latestEmailsMeta.textContent = emails.length === 1 ? "1 message" : `${emails.length} messages`;

    if (emails.length === 0) {
        elements.latestEmailsList.innerHTML = emptyState("No inbox messages found.");
        return;
    }

    elements.latestEmailsList.innerHTML = emails.map((email) => `
        <article class="summary-card" onclick="openGmailMessage('${email.message_id}', event)" style="cursor: pointer;">
            <div class="summary-header">
                <div class="summary-details">
                    <span class="summary-sender">${escapeHtml(email.sender || "Unknown Sender")}</span>
                    <span class="summary-subject">${escapeHtml(email.subject || "(no subject)")}</span>
                </div>
            </div>
            <p class="summary-text">${escapeHtml(shortEmailBody(email.body))}</p>
            <div class="summary-meta">
                <span class="summary-date">${escapeHtml(formatSummaryDate(email.date))}</span>
            </div>
        </article>
    `).join("");
}

function shortEmailBody(body) {
    if (!body) {
        return "No plain-text preview available.";
    }

    const normalized = String(body).replace(/\s+/g, " ").trim();
    return normalized.length > 140 ? `${normalized.slice(0, 137)}...` : normalized;
}

function renderEmailSummaries(summariesList) {
    elements.summariesMeta.textContent = summariesList.length === 1 ? "1 item" : `${summariesList.length} items`;

    if (summariesList.length === 0) {
        elements.emailSummariesList.innerHTML = emptyState("No recent email summaries.");
        return;
    }

    elements.emailSummariesList.innerHTML = summariesList.map((summary) => `
        <article class="summary-card" onclick="openGmailMessage('${summary.source_email_id}', event)" style="cursor: pointer;">
            <div class="summary-header">
                <div class="summary-details">
                    <span class="summary-sender">${escapeHtml(summary.sender || 'Unknown Sender')}</span>
                    <span class="summary-subject">${escapeHtml(summary.subject || '(no subject)')}</span>
                </div>
                <button class="dismiss-summary-button" type="button" data-summary-id="${summary.id}" aria-label="Dismiss summary">✕</button>
            </div>
            <p class="summary-text">${escapeHtml(summary.summary)}</p>
            <div class="summary-meta">
                <span class="summary-date">${escapeHtml(formatSummaryDate(summary.received_date || summary.created_at))}</span>
            </div>
        </article>
    `).join("");

    elements.emailSummariesList.querySelectorAll(".dismiss-summary-button").forEach((button) => {
        button.addEventListener("click", () => dismissSummary(button.dataset.summaryId));
    });
}

async function dismissSummary(summaryId) {
    try {
        const response = await fetch(API_ENDPOINTS.deleteSummary(summaryId), {
            method: "DELETE",
        });

        if (!response.ok) {
            throw new Error(`DELETE summary failed with ${response.status}`);
        }

        await fetchEmailSummaries();
    } catch (error) {
        console.error("Unable to delete summary:", error);
        showError("This summary could not be dismissed. Please try again.");
    }
}

function formatSummaryDate(dateValue) {
    if (!dateValue) return "";
    try {
        const date = new Date(dateValue);
        if (isNaN(date.getTime())) {
            return String(dateValue);
        }
        return date.toLocaleDateString(undefined, {
            month: "short",
            day: "numeric",
            hour: "numeric",
            minute: "2-digit"
        });
    } catch (e) {
        return String(dateValue);
    }
}

window.openGmailMessage = async function(messageId, event) {
    if (event) {
        if (event.target.tagName === 'BUTTON' || event.target.closest('button')) {
            return;
        }
    }
    if (!messageId) return;
    const url = `https://mail.google.com/mail/u/0/#all/${messageId}`;
    const desktopApi = window.pywebview?.api;
    if (desktopApi && typeof desktopApi.open_in_browser === "function") {
        try {
            await desktopApi.open_in_browser(url);
            return;
        } catch (error) {
            console.error("Native open failed:", error);
        }
    }
    window.open(url, "_blank");
};
