async function load() {

    try {

        const response = await fetch(
            "/api/settings"
        );

        const s = await response.json();

        document.getElementById(
            "area"
        ).value = s.AREA_NAME || "";

        document.getElementById(
            "cameraId"
        ).textContent =
            s.CAMERA_ID || "-";

        document.getElementById(
            "dndenabled"
        ).checked =
            Boolean(s.DND_ENABLED);

        document.getElementById(
            "dndstart"
        ).value =
            s.DND_START || "19:00";

        document.getElementById(
            "dndend"
        ).value =
            s.DND_END || "10:00";

    } catch {

        document.getElementById(
            "msg"
        ).textContent =
            "Unable to load settings.";
    }
}


async function save() {

    const message =
        document.getElementById("msg");

    message.textContent =
        "Saving...";


    const payload = {

        AREA_NAME:
            document.getElementById(
                "area"
            ).value,

        DND_ENABLED:
            document.getElementById(
                "dndenabled"
            ).checked,

        DND_START:
            document.getElementById(
                "dndstart"
            ).value,

        DND_END:
            document.getElementById(
                "dndend"
            ).value
    };


    try {

        const response = await fetch(
            "/api/settings",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify(
                    payload
                )
            }
        );


        const result =
            await response.json();


        if (response.ok && result.AREA_NAME) {

            message.className =
                "success-message";

            message.textContent =
                "Settings saved.";

        } else {

            message.className =
                "error-message";

            message.textContent =
                "Save failed.";
        }

    } catch {

        message.className =
            "error-message";

        message.textContent =
            "Unable to save settings.";
    }
}


load();