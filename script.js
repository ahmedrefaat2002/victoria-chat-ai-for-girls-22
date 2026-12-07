
const chat = document.getElementById("chat");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const storageStatus = document.getElementById("storageStatus");
const storageKey = "victoria-chat-history-v1";
const welcomeMessage = chat.querySelector(".message.assistant").innerText.trim();
const emergencyTerms = /\b(?:chest pain|trouble breathing|difficulty breathing|shortness of breath|can't breathe|cannot breathe|unconscious|fainting|seizure|overdose|poisoning|suicid\w*|self[- ]harm)\b|\b(?:severe|heavy|uncontrolled)\b.{0,30}\b(?:pain|bleeding)\b|\b(?:pain|bleeding)\b.{0,30}\b(?:severe|heavy|uncontrolled)\b/iu;
const tamponUrgentSymptoms = /\b(?:sudden|high)\s+fever\b|\bfever\b|\brash\b|\bvomiting\b|\bdiarrhea\b|\bdizziness\b|\bfainting\b/iu;
const spanishMarkers = /[¿¡ñáéíóú]|\b(?:hola|buenos dias|buenas tardes|buenas noches|como|que tal|periodo|regla|menstruacion|toalla|compresa|tampón|tampones|sangre|ciclo|contar|estoy|bien|genial|perfecto|perfecta|gracias)\b/iu;
const healthTerms = /\b(?:health|medical|symptom|symptoms|doctor|clinic|medicine|medication|treatment|disease|illness|pain|women|woman|girls|girl|female|period|periods|menstrual|menstruation|menstruación|menstruacion|periodo|regla|bleeding|blood|sangre|pad|pads|tampon|tampons|tampón|tampones|toalla|compresa|cycle|ciclo|pregnan\w*|birth control|contracept\w*|fertility|menopause|breast|ovary|ovarian|uterus|uterine|cervix|cervical|vagina|vaginal|vulva|pcos|endometriosis|pap smear|mammogram|puberty|breastfeeding|nursing|infection|vaccine|vaccination|nutrition|diet|weight|exercise|mental health|anxiety|depression|urinary|uti|osteoporosis|anemia|anaemia|thyroid|skin|acne|rash|discharge|sexual health|wellness|self[- ]harm|suicid\w*)\b/iu;
const responseDataPromise = loadResponseData().catch((error) => {
    console.error("Could not load offline answers:", error);
    storageStatus.textContent = "Offline answers couldn't load. Check the site files and reload.";
    return null;
});
let conversation = [];
let isSending = false;

async function sendMessage() {
    const message = userInput.value.trim();

    if (message === "" || isSending) {
        return;
    }

    addMessage(message, "user");
    userInput.value = "";
    isSending = true;
    setControlsDisabled(true);

    try {
        if (message.length > 500) {
            throw new Error("Please keep your question under 500 characters.");
        }

        const responseData = await responseDataPromise;
        if (!responseData) {
            throw new Error("Offline answers are unavailable. Please reload the page.");
        }

        const result = createResponse(message, responseData);
        addMessage(result.reply, "assistant", result.searchUrl);
    } catch (error) {
        const messageText = error instanceof Error
            ? error.message
            : "The offline helper couldn't answer. Please try again.";
        addMessage(messageText, "assistant");
    } finally {
        isSending = false;
        setControlsDisabled(false);
        userInput.focus();
    }
}

async function loadResponseData() {
    const url = new URL("offline_answers.json", document.baseURI);
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Offline answers returned HTTP ${response.status}.`);
    }

    const data = await response.json();
    if (!isResponseData(data)) {
        throw new Error("Offline answer data has an invalid format.");
    }
    return data;
}

function isResponseData(data) {
    const isReplyMap = (value) => value !== null &&
        typeof value === "object" &&
        !Array.isArray(value) &&
        Object.values(value).every((reply) => typeof reply === "string");
    const isStringArray = (value) => Array.isArray(value) &&
        value.every((item) => typeof item === "string");

    return data !== null &&
        typeof data === "object" &&
        isReplyMap(data.conversation) &&
        isReplyMap(data.periodHealth) &&
        isStringArray(data.positiveSmallTalk) &&
        isStringArray(data.smallTalk) &&
        isStringArray(data.sourceSites);
}

function createResponse(message, data) {
    const normalized = normalizeText(message);
    const spanish = spanishMarkers.test(message);

    if (emergencyTerms.test(message)) {
        return {
            reply: spanish
                ? "Esto podría ser una emergencia. Llama al número local de emergencias o acude a urgencias ahora. No dependas de resultados de búsqueda para síntomas urgentes."
                : "This may be an emergency. Call your local emergency number or go to an emergency department now. Do not rely on search results for urgent symptoms."
        };
    }

    if (/\btampons?\b|\btampón\b|\btampones\b/iu.test(message) && tamponUrgentSymptoms.test(message)) {
        return {
            reply: spanish
                ? "Fiebre repentina, sarpullido, vómitos, diarrea, mareo o desmayo durante o poco después de usar un tampón pueden ser señales de síndrome de choque tóxico. Quítate el tampón y busca atención médica urgente ahora."
                : "Sudden fever, rash, vomiting, diarrhea, dizziness, or fainting during or soon after tampon use can be signs of toxic shock syndrome. Remove the tampon and seek urgent medical care now."
        };
    }

    if (Object.prototype.hasOwnProperty.call(data.periodHealth, normalized)) {
        return { reply: data.periodHealth[normalized] };
    }
    if (Object.prototype.hasOwnProperty.call(data.conversation, normalized)) {
        return { reply: data.conversation[normalized] };
    }
    if (data.positiveSmallTalk.includes(normalized)) {
        return {
            reply: spanish
                ? "¡Me alegra! ❤️ ¿En qué puedo ayudarte hoy?"
                : "That's great to hear! ❤️ How can I help you today?"
        };
    }
    if (data.smallTalk.includes(normalized)) {
        return {
            reply: spanish
                ? "¡Hola, cariño! 😘 Estoy muy bien, gracias por preguntar. Soy Victoria AI y puedo ayudarte con información de salud para mujeres y niñas. ¿Y tú, cómo estás?"
                : "Hi, darling! 😘 I'm doing well, thanks for asking. I'm Victoria AI, here to help with women's and girls' health information. How are you?"
        };
    }

    if (!healthTerms.test(message)) {
        return {
            reply: spanish
                ? "Solo puedo ayudar con información sobre la salud de mujeres y niñas. Haz una pregunta relacionada con la salud para ver resultados de Google."
                : "I only help with women's and girls' health information. Ask a health-related question to get Google Search results."
        };
    }

    const periodReply = createPeriodAnswer(message, spanish);
    if (periodReply) {
        return {
            reply: periodReply,
            searchUrl: createGoogleSearchUrl(message, spanish, data.sourceSites)
        };
    }

    return {
        reply: spanish
            ? "Aquí tienes resultados de Google de fuentes de salud seleccionadas. Son información general, no un diagnóstico ni un tratamiento. Evita incluir nombres u otros datos que te identifiquen."
            : "Here are Google Search results from selected health-information sources. They are for general information, not diagnosis or treatment. Avoid putting names or other identifying details in your search.",
        searchUrl: createGoogleSearchUrl(message, spanish, data.sourceSites)
    };
}

function normalizeText(message) {
    return message.toLowerCase()
        .replace(/[^\p{L}\p{N}_]+/gu, " ")
        .trim()
        .replace(/\bhow areu\b/g, "how are u");
}

function createGoogleSearchUrl(message, spanish, sourceSites) {
    const prefix = spanish
        ? "salud menstrual de mujeres y adolescentes"
        : "women and girls health";
    const siteFilter = sourceSites.map((site) => `site:${site}`).join(" OR ");
    const query = `${prefix} ${message} (${siteFilter})`;
    return `https://www.google.com/search?${new URLSearchParams({ q: query })}`;
}

function createPeriodAnswer(message, spanish) {
    const text = message.toLowerCase();
    const hasPads = /\b(?:pads?|sanitary pads?|toallas?|compresas?)\b/iu.test(text);
    const hasTampons = /\b(?:tampons?|tampón|tampones)\b/iu.test(text);

    if (hasPads && hasTampons) {
        return spanish
            ? "Las compresas se pegan a la ropa interior, con el lado absorbente hacia el cuerpo; cámbialas cuando estén llenas o húmedas y tíralas a la basura, no al inodoro. Los tampones son opcionales: lávate las manos, sigue las instrucciones del paquete, usa la menor absorción necesaria y cámbialos cada 4 a 8 horas; nunca dejes uno puesto más de 8 horas. Si te duele o incomoda, deja de usarlo y pide ayuda a un profesional de salud."
            : "Pads stick to underwear, with the absorbent side facing the body; change them when wet or full and put used pads in a bin, not the toilet. Tampons are optional: wash your hands, follow the package directions, use the lowest absorbency needed, and change every 4 to 8 hours—never wear one for more than 8 hours. Stop and ask a health professional if insertion or wearing one hurts.";
    }

    if (hasTampons) {
        return spanish
            ? "Los tampones son opcionales; también puedes usar compresas. Lávate las manos antes y después, sigue las instrucciones del paquete, usa la menor absorción necesaria y cámbialo cada 4 a 8 horas. Nunca dejes un tampón puesto más de 8 horas y úsalo solo durante la regla. Si duele o incomoda, deja de usarlo y consulta a un profesional de salud."
            : "Tampons are optional; pads are another choice. Wash your hands before and after, follow the package directions, use the lowest absorbency needed, and change every 4 to 8 hours. Never wear one for more than 8 hours, and use it only during your period. Stop and ask a health professional if it hurts or feels uncomfortable.";
    }

    if (hasPads) {
        return spanish
            ? "Las compresas se colocan en la ropa interior, no dentro del cuerpo. Pega el lado adhesivo a la ropa interior y deja el lado absorbente hacia el cuerpo. Cámbiala cuando esté llena o húmeda y con regularidad; lávate las manos antes y después. Envuelve las desechables y tíralas a la basura, no al inodoro. Son una opción sencilla para empezar."
            : "Pads go in your underwear, not inside your body. Stick the adhesive side to the underwear and keep the absorbent side facing your body. Change the pad regularly and when it is wet or full; wash your hands before and after. Wrap disposable pads and put them in a bin, not the toilet. Pads are a simple option when starting.";
    }

    if (/\b(?:color|colour|blood|sangre|coloración|coloracion)\b/iu.test(text)) {
        return spanish
            ? "La sangre puede verse roja cuando el flujo es más abundante y rosa o marrón en días de flujo ligero. Estos cambios de color suelen ser normales; el color por sí solo no permite saber si hay un problema. Consulta a un profesional si tienes dolor intenso, fiebre, mal olor o un cambio que te preocupa."
            : "Period blood can look red on heavier-flow days and pink or brown on lighter days. These color changes are often normal; color alone cannot tell whether something is wrong. Ask a health professional about severe pain, fever, a bad smell, or a change that worries you.";
    }

    if (/\b(?:cycle|ciclo|count|contar|track|tracking|calendar|calendario|record|registrar)\b/iu.test(text)) {
        return spanish
            ? "Para contar el ciclo, el día 1 es el primer día de sangrado. Cuenta desde ese día hasta el primer día de la siguiente regla; no cuentes solo los días de sangrado. Anota cada fecha de inicio en un calendario. Por ejemplo, del 1 al 29 de abril hay un ciclo de 28 días. En la adolescencia los ciclos pueden variar; consulta a un profesional si el sangrado es muy abundante, el dolor es intenso o algo te preocupa."
            : "To count a menstrual cycle, Day 1 is the first day bleeding starts. Count from that date to the first day of the next period; do not count only the bleeding days. Write each start date on a calendar. For example, April 1 to April 29 is a 28-day cycle. Cycles can vary during the teen years; ask a health professional if bleeding is very heavy, pain is severe, or something worries you.";
    }

    if (/\b(?:how long|how many days|duration|cuánto dura|cuanto dura|cuántos días|cuantos dias)\b/iu.test(text)) {
        return spanish
            ? "El sangrado de una regla suele durar entre 2 y 7 días, aunque puede variar. Anota cuándo empieza y termina. Consulta a un profesional si dura mucho más de lo habitual, es muy abundante o te preocupa."
            : "A period usually lasts 2 to 7 days, though it can vary. Write down when it starts and ends. Ask a health professional if it lasts much longer than usual, is very heavy, or worries you.";
    }

    if (/\b(?:period|periods|menstruation|menstruación|menstruacion|periodo|regla)\b/iu.test(text)) {
        return spanish
            ? "La menstruación es una parte normal del ciclo menstrual. La experiencia varía de una persona a otra, especialmente durante los primeros años. Puedes preguntar sobre productos, duración, ciclo o síntomas."
            : "A period is a normal part of the menstrual cycle. Experiences vary from person to person, especially during the first years. You can ask about products, duration, cycle tracking, or symptoms.";
    }

    return null;
}

function addMessage(text, sender, searchUrl) {
    const message = { text, sender };
    if (searchUrl) {
        message.searchUrl = searchUrl;
    }

    conversation.push(message);
    renderMessage(message);
    saveConversation();
}

function renderMessage(message) {
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("message", message.sender);
    messageDiv.textContent = message.text;

    if (message.searchUrl) {
        const link = document.createElement("a");
        link.href = message.searchUrl;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Open Google Search results";
        messageDiv.appendChild(link);
    }

    chat.appendChild(messageDiv);
    chat.scrollTop = chat.scrollHeight;
}

function renderConversation() {
    chat.replaceChildren();
    conversation.forEach(renderMessage);
}

function isStoredMessage(value) {
    return value !== null &&
        typeof value === "object" &&
        typeof value.text === "string" &&
        (value.sender === "user" || value.sender === "assistant") &&
        (value.searchUrl === undefined || isGoogleSearchUrl(value.searchUrl));
}

function restoreConversation() {
    let savedConversation;

    try {
        savedConversation = localStorage.getItem(storageKey);
    } catch (error) {
        console.error("Could not read the saved conversation:", error);
        conversation = [{ text: welcomeMessage, sender: "assistant" }];
        renderConversation();
        storageStatus.textContent = "Browser storage is unavailable. This chat may not be saved after closing.";
        return;
    }

    if (savedConversation === null) {
        conversation = [{ text: welcomeMessage, sender: "assistant" }];
        renderConversation();
        return;
    }

    try {
        const savedMessages = JSON.parse(savedConversation);
        if (!Array.isArray(savedMessages) || !savedMessages.every(isStoredMessage)) {
            throw new Error("Saved chat history has an invalid format.");
        }

        conversation = savedMessages;
        renderConversation();
        storageStatus.textContent = "Saved conversation restored. It stays only in this browser on this device.";
    } catch (error) {
        console.error("Could not restore the saved conversation:", error);
        conversation = [{ text: welcomeMessage, sender: "assistant" }];
        renderConversation();
        storageStatus.textContent = "Saved chat could not be read. Existing browser data was not deleted.";
    }
}

function saveConversation() {
    try {
        localStorage.setItem(storageKey, JSON.stringify(conversation));
        storageStatus.textContent = "Conversation auto-saved only in this browser on this device.";
    } catch (error) {
        console.error("Could not save the conversation:", error);
        storageStatus.textContent = "Auto-save failed. Browser storage may be full or disabled; this chat may not persist.";
    }
}

function isGoogleSearchUrl(value) {
    try {
        const url = new URL(value);
        return url.protocol === "https:" &&
            url.hostname === "www.google.com" &&
            url.pathname === "/search";
    } catch {
        return false;
    }
}

function setControlsDisabled(disabled) {
    sendBtn.disabled = disabled;
    clearBtn.disabled = disabled;
    userInput.disabled = disabled;
}

sendBtn.addEventListener("click", sendMessage);
restoreConversation();

userInput.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
});

clearBtn.addEventListener("click", function() {
    conversation = [{ text: welcomeMessage, sender: "assistant" }];
    renderConversation();

    try {
        localStorage.removeItem(storageKey);
        storageStatus.textContent = "Conversation cleared from this browser. New messages will auto-save.";
    } catch (error) {
        console.error("Could not clear the saved conversation:", error);
        storageStatus.textContent = "Couldn't clear saved chat from browser storage.";
    }
});
