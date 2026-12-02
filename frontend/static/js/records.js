function formatDate(value) {
    if (!value) return "Unknown time";

    try {
        return new Date(value).toLocaleString();
    } catch {
        return value;
    }
}


function getImageUrl(path) {

    if (!path) {
        return "";
    }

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

    if (status === "CONFIRMED") {
        return "status-confirmed";
    }

    if (status === "REJECTED") {
        return "status-rejected";
    }

    if (status === "CLEANED") {
        return "status-cleaned";
    }

    return "status-pending";
}


async function load() {

    try {

        const response = await fetch("/api/incidents");

        if (!response.ok) {
            throw new Error("Failed to load records");
        }

        const records = await response.json();

        const container =
            document.getElementById("records");


        if (!records.length) {

            container.innerHTML = `
                <div class="panel">
                    <h3>No incidents recorded yet.</h3>
                    <p style="color:#aaa;">
                        Detected disposal incidents will appear here.
                    </p>
                </div>
            `;

            return;
        }


        container.innerHTML = records.map(record => {

            const imageUrl =
                getImageUrl(record.image_path);


            return `
                <div class="record">

                    <div class="record-header">

                        <div>

                            <h2>
                                ${record.waste_class || "Candidate object"}
                            </h2>

                            <span class="badge">
                                ${record.area || "Area"}
                            </span>

                        </div>

                        <span class="status-badge ${statusClass(record.status)}">
                            ${record.status || "PENDING"}
                        </span>

                    </div>


                    ${
                        imageUrl
                        ?
                        `
                        <div class="record-image">
                            <img
                                src="${imageUrl}"
                                alt="Incident snapshot"
                            >
                        </div>
                        `
                        :
                        ""
                    }


                    <div class="record-details">

                        <p>
                            <strong>Event confidence:</strong>
                            ${Number(
                                record.event_confidence || 0
                            ).toFixed(2)}
                        </p>

                        <p>
                            <strong>Person Track ID:</strong>
                            ${record.person_track_id ?? "N/A"}
                        </p>

                        <p>
                            <strong>Object Track ID:</strong>
                            ${
                                record.waste_track_id ??
                                record.garbage_track_id ??
                                "N/A"
                            }
                        </p>

                        <p>
                            <strong>Object:</strong>
                            ${
                                record.waste_class ??
                                record.garbage_class ??
                                "N/A"
                            }
                        </p>

                        <p>
                            <strong>Detected:</strong>
                            ${formatDate(record.created_at)}
                        </p>

                        <p>
                            <strong>Incident ID:</strong>
                            ${record._id || "N/A"}
                        </p>

                        ${
                            record.feedback_at
                            ?
                            `
                            <p>
                                <strong>Feedback received:</strong>
                                ${formatDate(record.feedback_at)}
                            </p>
                            `
                            :
                            ""
                        }

                    </div>

                </div>
            `;

        }).join("");


    } catch (error) {

        document.getElementById("records").innerHTML = `
            <div class="panel">
                <h3>Unable to load records.</h3>
                <p style="color:#aaa;">
                    Make sure the Debris Deputy server is running.
                </p>
            </div>
        `;

        console.error(error);
    }
}


load();

setInterval(load, 5000);