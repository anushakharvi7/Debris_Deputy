async function loadAuthorities() {

    const container = document.getElementById("authority-list");

    try {

        const response = await fetch("/api/authority/list");

        if (!response.ok) {
            throw new Error("Failed to load authority accounts");
        }

        const authorities = await response.json();

        if (!authorities.length) {

            container.innerHTML = `
                <div class="record">
                    <h3>No municipal accounts registered</h3>
                    <p style="color:#aaa;">
                        Registered authority accounts will appear here.
                    </p>
                </div>
            `;

            return;
        }


        container.innerHTML = authorities.map(authority => {

            return `
                <div class="authority-card">

                    <div class="authority-top">

                        <div>
                            <h3>
                                ${authority.authority_name || "Unnamed Authority"}
                            </h3>

                            <span class="badge">
                                ${authority.status || "REGISTERED"}
                            </span>
                        </div>

                    </div>


                    <div class="authority-details">

                        <p>
                            <strong>Officer:</strong>
                            ${authority.officer_name || "N/A"}
                        </p>

                        <p>
                            <strong>Email:</strong>
                            ${authority.email || "N/A"}
                        </p>

                        <p>
                            <strong>Phone:</strong>
                            ${authority.phone || "N/A"}
                        </p>

                        <p>
                            <strong>Municipality:</strong>
                            ${authority.municipality || "N/A"}
                        </p>

                        <p>
                            <strong>Registered:</strong>
                            ${
                                authority.created_at
                                ?
                                new Date(authority.created_at).toLocaleString()
                                :
                                "N/A"
                            }
                        </p>

                    </div>

                </div>
            `;

        }).join("");

    } catch (error) {

        container.innerHTML = `
            <div class="record">
                <p>Unable to load municipal accounts.</p>
            </div>
        `;

        console.error(error);
    }
}


document
    .getElementById("authority-form")
    .addEventListener("submit", async function(event) {

        event.preventDefault();

        const message = document.getElementById("authority-message");

        const payload = {

            authority_name:
                document.getElementById("authority_name").value,

            officer_name:
                document.getElementById("officer_name").value,

            email:
                document.getElementById("email").value,

            phone:
                document.getElementById("phone").value,

            municipality:
                document.getElementById("municipality").value,

            password:
                document.getElementById("password").value
        };


        try {

            const response = await fetch(
                "/api/authority/register",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(payload)
                }
            );

            const result = await response.json();


            if (!result.ok) {

                message.textContent =
                    result.error || "Registration failed.";

                return;
            }


            message.textContent =
                "Municipal authority registered successfully.";

            document
                .getElementById("authority-form")
                .reset();

            await loadAuthorities();

        } catch (error) {

            message.textContent =
                "Unable to connect to the server.";

            console.error(error);
        }

    });


loadAuthorities();

setInterval(loadAuthorities, 5000);