function formatDate(value) {
    if (!value) return "Unknown time";

    try {
        return new Date(value).toLocaleString();
    } catch {
        return value;
    }
}


function getImageUrl(path) {
    if (!path) return "";

    const normalized = path.replaceAll("\\", "/");
    const marker = "/snapshots/";

    const index = normalized.toLowerCase().lastIndexOf(marker);

    if (index !== -1) {
        const filename = normalized.substring(
            index + marker.length
        );

        return "/snapshots/" + encodeURIComponent(filename);
    }

    return "";
}


function statusClass(status) {
    if (status === "CONFIRMED") return "status-confirmed";
    if (status === "REJECTED") return "status-rejected";
    if (status === "CLEANED") return "status-cleaned";

    return "status-pending";
}


async function loadNotifications() {

    try {

        const response = await fetch("/api/notifications");

        if (!response.ok) {
            throw new Error("Failed to load notifications");
        }

        const data = await response.json();

        const container = document.getElementById("notifications");
        const statusBox = document.getElementById("notification-status");

        statusBox.textContent =
            `${data.length} notification${data.length === 1 ? "" : "s"} recorded.`;

        if (!data.length) {

            container.innerHTML = `
                <div class="panel">
                    <h3>No notifications yet</h3>
                    <p style="color:#aaa;">
                        When Debris Deputy detects a disposal event,
                        the notification will appear here.
                    </p>
                </div>
            `;

            return;
        }

        container.innerHTML = data.map(item => {

            const imageUrl = getImageUrl(item.image_path);

            return `
                <div class="notification-card">

                    <div class="notification-header">

                        <div>
                            <span class="badge">
                                DISPOSAL INCIDENT
                            </span>

                            <h2>
                                Suspected disposal detected
                            </h2>
                        </div>

                        <span class="status-badge ${statusClass(item.status)}">
                            ${item.status || "PENDING"}
                        </span>

                    </div>

                    <div class="notification-content">

                        <div class="notification-image">

                            ${
                                imageUrl
                                ?
                                `<img src="${imageUrl}" alt="Incident snapshot">`
                                :
                                `<div class="no-image">
                                    Snapshot unavailable
                                </div>`
                            }

                        </div>

                        <div class="notification-details">

                            <p>
                                <strong>Area:</strong>
                                ${item.area || "Unknown"}
                            </p>

                            <p>
                                <strong>Object:</strong>
                                ${item.waste || "Candidate"}
                            </p>

                            <p>
                                <strong>Event confidence:</strong>
                                ${Number(item.confidence || 0).toFixed(2)}
                            </p>

                            <p>
                                <strong>Detected:</strong>
                                ${formatDate(item.created_at)}
                            </p>

                            <p>
                                <strong>Incident ID:</strong>
                                <span class="incident-id">
                                    ${item.id || "N/A"}
                                </span>
                            </p>

                            <div class="response-info">

                                ${
                                    item.status === "CONFIRMED"
                                    ?
                                    `
                                    <strong>Response:</strong>
                                    Confirmed as garbage
                                    `
                                    :
                                    item.status === "REJECTED"
                                    ?
                                    `
                                    <strong>Response:</strong>
                                    Marked as not garbage
                                    `
                                    :
                                    `
                                    <strong>Response:</strong>
                                    Waiting for feedback
                                    `
                                }

                            </div>

                        </div>

                    </div>

                </div>
            `;

        }).join("");

    } catch (error) {

        document.getElementById("notification-status").textContent =
            "Unable to load notifications.";

        console.error(error);
    }
}


loadNotifications();

setInterval(loadNotifications, 3000);