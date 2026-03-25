document.addEventListener("DOMContentLoaded", () => {
  const chatInput = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  const chatHistory = document.getElementById("chat-history");

  // Function to add a message to the UI
  function appendMessage(sender, text) {
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("message", `${sender}-message`);

    const contentDiv = document.createElement("div");
    contentDiv.classList.add("message-content");

    // If it's a typing indicator, add the dots. Otherwise, add the text.
    // If it's a typing indicator, add the dots. Otherwise, add the text.
    if (text === "typing") {
      contentDiv.innerHTML =
        '<div class="typing-dots"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';
      messageDiv.id = "typing-indicator";
    } else {
      // Format Markdown to HTML for the chat bubbles
      let formattedText = text
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>");

      contentDiv.innerHTML = formattedText; // Use innerHTML
    }

    messageDiv.appendChild(contentDiv);
    chatHistory.appendChild(messageDiv);

    // Auto-scroll to bottom
    chatHistory.scrollTop = chatHistory.scrollHeight;
  }

  // Function to handle sending the message
  async function sendMessage() {
    const text = chatInput.value.trim();
    if (!text) return;

    // 1. Show user message
    appendMessage("user", text);
    chatInput.value = ""; // Clear input

    // 2. Show AI typing indicator
    appendMessage("ai", "typing");

    try {
      // 3. Call the FastAPI backend
      const response = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text }),
      });

      if (!response.ok) throw new Error("API Request Failed");

      const data = await response.json();

      // 4. Remove typing indicator and show real response
      document.getElementById("typing-indicator").remove();
      appendMessage("ai", data.response);
    } catch (error) {
      document.getElementById("typing-indicator").remove();
      appendMessage(
        "ai",
        "I'm sorry, I am having trouble connecting to the server right now. Please make sure the FastAPI backend is running.",
      );
    }
  }

  // Listeners for click and Enter key
  sendBtn.addEventListener("click", sendMessage);

  chatInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") {
      sendMessage();
    }
  });
});
