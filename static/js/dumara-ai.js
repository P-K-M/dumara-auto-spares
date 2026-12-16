(function () {
    "use strict";

    const workspace = document.getElementById("dumaraAiWorkspace");
    if (!workspace) return;

    const form = document.getElementById("aiComposer");
    const input = document.getElementById("aiMessageInput");
    const conversation = document.getElementById("aiConversation");
    const sendButton = document.getElementById("aiSendButton");
    const chatEndpoint = workspace.dataset.chatUrl;
    const catalogueEndpoint = workspace.dataset.catalogueUrl;
    const history = [];

    function getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        return parts.length === 2 ? parts.pop().split(";").shift() : "";
    }

    function appendMessage(text, role, note) {
        const wrapper = document.createElement("div");
        wrapper.className = `ai-message ${role === "user" ? "ai-message-user" : "ai-message-assistant"}`;
        if (role !== "user") {
            const avatar = document.createElement("div");
            avatar.className = "ai-message-avatar";
            const icon = document.createElement("i");
            icon.className = "fas fa-bolt";
            icon.setAttribute("aria-hidden", "true");
            avatar.appendChild(icon);
            wrapper.appendChild(avatar);
        }
        const bubble = document.createElement("div");
        bubble.className = "ai-message-bubble";
        const paragraph = document.createElement("p");
        paragraph.textContent = text;
        bubble.appendChild(paragraph);
        if (note) {
            const small = document.createElement("small");
            small.textContent = note;
            bubble.appendChild(small);
        }
        wrapper.appendChild(bubble);
        conversation.appendChild(wrapper);
        conversation.scrollTop = conversation.scrollHeight;
        return bubble;
    }

    function renderProducts(parent, products) {
        if (!Array.isArray(products) || products.length === 0) return;
        const list = document.createElement("div");
        list.className = "ai-product-results";
        products.forEach((product) => {
            const card = document.createElement(product.url ? "a" : "div");
            card.className = "ai-product-result";
            if (product.url) card.href = product.url;
            card.setAttribute("aria-label", `View ${product.name}`);
            if (product.image) {
                const image = document.createElement("img");
                image.src = product.image;
                image.alt = product.name || "Automotive part";
                image.loading = "lazy";
                card.appendChild(image);
            }
            const details = document.createElement("div");
            const title = document.createElement("h4");
            title.textContent = product.name || "Catalogue part";
            const partNumber = document.createElement("p");
            partNumber.textContent = `Part No: ${product.part_number || "Not listed"}`;
            details.append(title, partNumber);
            const meta = document.createElement("div");
            meta.className = "ai-product-meta";
            [product.brand, product.category, product.price_label, product.stock_label].filter(Boolean).forEach((label) => {
                const tag = document.createElement("span");
                tag.textContent = label;
                meta.appendChild(tag);
            });
            details.appendChild(meta);
            card.appendChild(details);
            list.appendChild(card);
        });
        parent.appendChild(list);
    }

    async function postJson(url, payload) {
        const response = await fetch(url, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken"),
                "X-Requested-With": "XMLHttpRequest"
            },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        return { response, data };
    }

    async function sendMessage(message) {
        const bubble = appendMessage("Thinking through your request...", "assistant");
        sendButton.disabled = true;
        input.disabled = true;
        try {
            let result = await postJson(chatEndpoint, { message, history: history.slice(-8) });
            let data = result.data;
            if (!result.response.ok && data.code === "ai_disabled") {
                // The site remains useful before the owner funds/activates the API.
                result = await postJson(catalogueEndpoint, { message });
                data = result.data;
                bubble.textContent = "The AI conversation service is not activated yet, but I can search Dumara's live catalogue. " + (data.message || "");
            } else if (!result.response.ok) {
                bubble.textContent = data.message || "I could not complete that request. Please try again.";
                return;
            } else {
                bubble.textContent = data.message || "I could not complete that request. Please try again.";
            }
            const displayProducts = [];
            const seenProducts = new Set();

            const productGroups = [
                data.products,
                data.fitment && data.fitment.matches
            ];

            productGroups.forEach((group) => {
                if (!Array.isArray(group)) return;

                group.forEach((product) => {
                    const key = [
                        product.part_number || "",
                        product.name || ""
                    ].join("|").toLowerCase();

                    if (!seenProducts.has(key)) {
                        seenProducts.add(key);
                        displayProducts.push(product);
                    }
                });
            });

            renderProducts(bubble, displayProducts);
            if (data.fitment && data.fitment.message) {
                const note = document.createElement("small");
                note.textContent = `Fitment status: ${data.fitment.status}. ${data.fitment.message}`;
                bubble.appendChild(note);
            }
            if (data.notice) {
                const note = document.createElement("small");
                note.textContent = data.notice;
                bubble.appendChild(note);
            }
            history.push({ role: "user", content: message });
            history.push({ role: "assistant", content: data.message || "" });
            if (history.length > 8) history.splice(0, history.length - 8);
        } catch (error) {
            bubble.textContent = "I could not reach Dumara just now. Please try again or use Request a Part.";
        } finally {
            sendButton.disabled = false;
            input.disabled = false;
            input.focus();
            conversation.scrollTop = conversation.scrollHeight;
        }
    }

    form.addEventListener("submit", function (event) {
        event.preventDefault();
        const message = input.value.trim();
        if (message.length < 2) return;
        appendMessage(message, "user");
        input.value = "";
        sendMessage(message);
    });

    document.querySelectorAll(".ai-prompt-chip").forEach((button) => {
        button.addEventListener("click", () => {
            input.value = button.dataset.prompt || "";
            input.focus();
        });
    });
})();
