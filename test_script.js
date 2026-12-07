const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const source = fs.readFileSync("script.js", "utf8");
const responseData = JSON.parse(fs.readFileSync("offline_answers.json", "utf8"));
const storageKey = "victoria-chat-history-v1";

class FakeElement {
    constructor() {
        this.children = [];
        this.listeners = {};
        this.classList = { add: (...names) => names.forEach(() => {}) };
        this.value = "";
        this.disabled = false;
        this.textContent = "";
        this.scrollHeight = 0;
    }

    addEventListener(event, callback) {
        this.listeners[event] = callback;
    }

    appendChild(child) {
        this.children.push(child);
    }

    replaceChildren() {
        this.children = [];
    }

    focus() {}
}

function createChat(storage) {
    const fetchUrls = [];
    const chat = new FakeElement();
    const welcome = new FakeElement();
    welcome.innerText = "Welcome to Victoria AI.";
    chat.querySelector = () => welcome;

    const elements = new Map([
        ["chat", chat],
        ["userInput", new FakeElement()],
        ["sendBtn", new FakeElement()],
        ["clearBtn", new FakeElement()],
        ["storageStatus", new FakeElement()],
    ]);

    const document = {
        baseURI: "https://example.test/Victoria-AI-chat/",
        getElementById: (id) => elements.get(id),
        createElement: () => new FakeElement(),
    };

    vm.runInNewContext(source, {
        document,
        localStorage: storage,
        URL,
        URLSearchParams,
        console,
        fetch: async (url) => {
            fetchUrls.push(String(url));
            return {
            ok: true,
                json: async () => responseData,
            };
        },
    });

    return {
        chat,
        userInput: elements.get("userInput"),
        sendBtn: elements.get("sendBtn"),
        clearBtn: elements.get("clearBtn"),
        fetchUrls,
    };
}

async function main() {
    let savedValue = null;
    const storage = {
        getItem: () => savedValue,
        setItem: (_key, value) => { savedValue = value; },
        removeItem: () => { savedValue = null; },
    };

    const firstPage = createChat(storage);
    firstPage.userInput.value = "Hi";
    await firstPage.sendBtn.listeners.click();

    let savedMessages = JSON.parse(savedValue);
    assert.equal(savedMessages.length, 3);
    assert.equal(savedMessages[1].text, "Hi");
    assert.equal(savedMessages[2].text, "Heyyy! How are you doing?");
    assert.equal(firstPage.fetchUrls.length, 1);
    assert.ok(firstPage.fetchUrls[0].endsWith("/offline_answers.json"));

    firstPage.userInput.value = "What is a period?";
    await firstPage.sendBtn.listeners.click();
    savedMessages = JSON.parse(savedValue);
    assert.equal(savedMessages[savedMessages.length - 1].text, responseData.periodHealth["what is a period"]);

    firstPage.userInput.value = "What are common symptoms of PCOS?";
    await firstPage.sendBtn.listeners.click();
    savedMessages = JSON.parse(savedValue);
    const searchMessageIndex = savedMessages.findIndex((message) => message.searchUrl);
    assert.ok(savedMessages[searchMessageIndex].searchUrl.startsWith("https://www.google.com/search?"));

    firstPage.userInput.value = "Hola";
    await firstPage.sendBtn.listeners.click();
    savedMessages = JSON.parse(savedValue);
    assert.ok(savedMessages[savedMessages.length - 1].text.startsWith("¡Hola"));

    firstPage.userInput.value = "I have a fever and rash after using a tampon";
    await firstPage.sendBtn.listeners.click();
    savedMessages = JSON.parse(savedValue);
    assert.match(savedMessages[savedMessages.length - 1].text, /seek urgent medical care/i);

    const reloadedPage = createChat(storage);
    assert.equal(reloadedPage.chat.children.length, 11);
    assert.equal(reloadedPage.chat.children[1].textContent, "Hi");
    assert.equal(
        reloadedPage.chat.children[searchMessageIndex].children[0].href,
        savedMessages[searchMessageIndex].searchUrl
    );

    reloadedPage.clearBtn.listeners.click();
    assert.equal(savedValue, null);
    assert.equal(reloadedPage.chat.children.length, 1);
    console.log("Chat auto-save, restore, and clear checks passed.");
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
