async function load() {

    try {

        const statsResponse =
            await fetch("/api/stats");

        const stats =
            await statsResponse.json();

        for (
            const key of [
                "total",
                "pending",
                "confirmed",
                "cleaned"
            ]
        ) {

            const element =
                document.getElementById(key);

            if (element) {
                element.textContent =
                    stats[key] ?? 0;
            }
        }


        const statusResponse =
            await fetch("/api/status");

        const status =
            await statusResponse.json();


        const statusElement =
            document.getElementById("status");


        if (!statusElement) {
            return;
        }


        if (status.running) {

            statusElement.textContent =
                `ONLINE — ${status.state}`;

        } else {

            statusElement.textContent =
                `OFFLINE — ${
                    status.error || "starting"
                }`;
        }

    } catch (error) {

        const statusElement =
            document.getElementById("status");

        if (statusElement) {
            statusElement.textContent =
                "SYSTEM CONNECTION ERROR";
        }
    }
}


load();

setInterval(
    load,
    3000
);