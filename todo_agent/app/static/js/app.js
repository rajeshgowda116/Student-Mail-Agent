const API_ENDPOINTS = {
    tasks: "/tasks",
    completeTask: (taskId) => `/tasks/${taskId}/complete`,
};

const elements = {
    sidePanel: document.querySelector("#sidePanel"),
    greeting: document.querySelector("#greeting"),
    currentDate: document.querySelector("#currentDate"),
    todayMeta: document.querySelector("#todayMeta"),
    messageArea: document.querySelector("#messageArea"),
    todayTasks: document.querySelector("#todayTasks"),
    upcomingTasks: document.querySelector("#upcomingTasks"),
    overdueTasks: document.querySelector("#overdueTasks"),
    todayCount: document.querySelector("#todayCount"),
    upcomingCount: document.querySelector("#upcomingCount"),
    overdueCount: document.querySelector("#overdueCount"),
    completedCount: document.querySelector("#completedCount"),
    openAppButton: document.querySelector("#openAppButton"),
    dismissButton: document.querySelector("#dismissButton"),
};

let tasks = [];
let isPywebviewReady = false;

document.addEventListener("DOMContentLoaded", () => {
    updateGreeting();
    bindActions();
    fetchTasks();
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

function renderTasks() {
    const groups = groupTasks(tasks);

    updateStatistics(groups);
    renderTodayTasks(groups.today);
    renderUpcomingTasks(groups.upcoming);
    renderOverdueTasks(groups.overdue);
}

function groupTasks(taskList) {
    const today = startOfDay(new Date());
    const tomorrow = addDays(today, 1);

    const activeTasks = taskList.filter((task) => !task.completed && task.due_date);
    const todayTasks = [];
    const upcomingTasks = [];
    const overdueTasks = [];

    activeTasks.forEach((task) => {
        const dueDate = new Date(task.due_date);
        const dueDay = startOfDay(dueDate);

        if (dueDay.getTime() === today.getTime()) {
            todayTasks.push(task);
        } else if (dueDay >= tomorrow) {
            upcomingTasks.push(task);
        } else {
            overdueTasks.push(task);
        }
    });

    const sortByDueDate = (a, b) => new Date(a.due_date) - new Date(b.due_date);

    return {
        today: todayTasks.sort(sortByDueDate),
        upcoming: upcomingTasks.sort(sortByDueDate),
        overdue: overdueTasks.sort(sortByDueDate),
        completed: taskList.filter((task) => task.completed),
    };
}

function updateStatistics(groups) {
    elements.todayCount.textContent = groups.today.length;
    elements.upcomingCount.textContent = groups.upcoming.length;
    elements.overdueCount.textContent = groups.overdue.length;
    elements.completedCount.textContent = groups.completed.length;
    elements.todayMeta.textContent = groups.today.length === 1 ? "1 item" : `${groups.today.length} items`;
}

function renderTodayTasks(todayTasks) {
    if (todayTasks.length === 0) {
        elements.todayTasks.innerHTML = emptyState("No tasks due today.");
        return;
    }

    elements.todayTasks.innerHTML = todayTasks.map((task) => `
        <article class="task-card">
            <div class="task-main">
                <div>
                    <div class="task-title">${escapeHtml(task.title)}</div>
                    <p class="task-description">${escapeHtml(shortDescription(task.description))}</p>
                    <div class="task-meta">
                        <span class="date-pill">${escapeHtml(formatDueTime(task.due_date))}</span>
                        ${priorityBadge(task.priority)}
                    </div>
                </div>
                <button class="complete-button" type="button" data-task-id="${task.id}" aria-label="Complete ${escapeHtml(task.title)}">✓</button>
            </div>
        </article>
    `).join("");

    elements.todayTasks.querySelectorAll(".complete-button").forEach((button) => {
        button.addEventListener("click", () => completeTask(button.dataset.taskId));
    });
}

function renderUpcomingTasks(upcomingTasks) {
    if (upcomingTasks.length === 0) {
        elements.upcomingTasks.innerHTML = emptyState("No upcoming deadlines.");
        return;
    }

    elements.upcomingTasks.innerHTML = upcomingTasks.map((task) => `
        <article class="task-card">
            <div class="task-title">${escapeHtml(task.title)}</div>
            <div class="task-meta">
                <span class="date-pill">${escapeHtml(formatDeadlineLabel(task.due_date))}</span>
                ${priorityBadge(task.priority)}
            </div>
        </article>
    `).join("");
}

function renderOverdueTasks(overdueTasks) {
    if (overdueTasks.length === 0) {
        elements.overdueTasks.innerHTML = emptyState("No overdue tasks.");
        return;
    }

    elements.overdueTasks.innerHTML = overdueTasks.map((task) => `
        <article class="task-card overdue">
            <div class="task-title">${escapeHtml(task.title)}</div>
            <div class="task-meta">
                <span class="date-pill">${escapeHtml(formatDueDate(task.due_date))}</span>
                <span class="date-pill">${escapeHtml(overdueLabel(task.due_date))}</span>
                ${priorityBadge(task.priority)}
            </div>
        </article>
    `).join("");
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

function formatDueTime(dateValue) {
    return new Date(dateValue).toLocaleTimeString(undefined, {
        hour: "numeric",
        minute: "2-digit",
    });
}

function formatDeadlineLabel(dateValue) {
    const today = startOfDay(new Date());
    const dueDay = startOfDay(new Date(dateValue));
    const daysUntilDue = Math.round((dueDay - today) / 86400000);

    if (daysUntilDue === 1) {
        return "Due Tomorrow";
    }

    if (daysUntilDue > 1 && daysUntilDue <= 7) {
        return `Due in ${daysUntilDue} days`;
    }

    return `Due ${new Date(dateValue).toLocaleDateString(undefined, {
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

function priorityBadge(priority) {
    const normalized = (priority || "medium").toLowerCase();
    const label = normalized.charAt(0).toUpperCase() + normalized.slice(1);
    const safePriority = ["high", "medium", "low"].includes(normalized) ? normalized : "medium";

    return `<span class="badge priority-${safePriority}">${escapeHtml(label)}</span>`;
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
