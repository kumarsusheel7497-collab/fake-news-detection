/**
 * Fake News Detection Frontend Application
 * 
 * Handles:
 *  - API communication with Flask backend
 *  - Real-time character counting
 *  - Result display and animations
 *  - Analysis history management
 *  - Sample text loading
 */

// ============================================
// CONFIGURATION
// ============================================
const API_BASE_URL = "http://localhost:5000";
const ENDPOINTS = {
    health: `${API_BASE_URL}/api/health`,
    predict: `${API_BASE_URL}/api/predict`,
    predictBatch: `${API_BASE_URL}/api/predict/batch`
};

// Analysis history stored in memory (and localStorage)
let analysisHistory = JSON.parse(localStorage.getItem("analysisHistory") || "[]");

// ============================================
// SAMPLE TEXTS
// ============================================
const SAMPLE_TEXTS = {
    fake: `BREAKING: Scientists at a secret underground laboratory have confirmed that the moon is actually a giant hologram projected by an ancient alien civilization. The discovery was made using a classified telescope that the government has been hiding from the public for decades. Anonymous sources within NASA have leaked documents showing that the space agency has known about this for years but covered it up to maintain control over the population. Several unnamed experts are calling this the biggest conspiracy in human history. Share this before it gets deleted!`,

    real: `The Federal Reserve announced Wednesday that it would raise its benchmark interest rate by 0.25 percentage points, bringing the federal funds rate to a range of 5.25% to 5.5%, the highest level in 22 years. The decision, which was widely expected by economists and market analysts, reflects the central bank's ongoing efforts to combat inflation, which has remained above the Fed's 2% target despite showing signs of moderation in recent months. Fed Chair Jerome Powell stated during the post-meeting press conference that the committee will continue to assess incoming data to determine the extent of additional policy firming that may be appropriate.`
};

// ============================================
// INITIALIZATION
// ============================================
document.addEventListener("DOMContentLoaded", function () {
    // Check API health on load
    checkAPIHealth();

    // Set up character counter
    const textarea = document.getElementById("newsInput");
    textarea.addEventListener("input", updateCharCount);

    // Set up Enter key handler (Ctrl+Enter to submit)
    textarea.addEventListener("keydown", function (e) {
        if (e.ctrlKey && e.key === "Enter") {
            analyzeNews();
        }
    });

    // Render existing history
    renderHistory();

    // Periodic health check every 30 seconds
    setInterval(checkAPIHealth, 30000);
});

// ============================================
// API HEALTH CHECK
// ============================================
async function checkAPIHealth() {
    const statusDot = document.getElementById("apiStatus");
    const statusText = document.getElementById("apiStatusText");

    try {
        const response = await fetch(ENDPOINTS.health, {
            method: "GET",
            signal: AbortSignal.timeout(5000) // 5s timeout
        });

        if (response.ok) {
            const data = await response.json();
            statusDot.className = "status-dot online";
            statusText.textContent = data.model_loaded ? "Model Ready" : "Model Loading...";
        } else {
            throw new Error("API returned error");
        }
    } catch (error) {
        statusDot.className = "status-dot offline";
        statusText.textContent = "API Offline";
        console.warn("API health check failed:", error.message);
    }
}

// ============================================
// CHARACTER COUNTER
// ============================================
function updateCharCount() {
    const textarea = document.getElementById("newsInput");
    const charCount = document.getElementById("charCount");
    const count = textarea.value.length;

    charCount.textContent = count.toLocaleString();

    // Visual feedback for character limit
    if (count > 9000) {
        charCount.style.color = "#ef4444";
    } else if (count > 7000) {
        charCount.style.color = "#f59e0b";
    } else {
        charCount.style.color = "";
    }
}

// ============================================
// MAIN ANALYSIS FUNCTION
// ============================================
async function analyzeNews() {
    const textarea = document.getElementById("newsInput");
    const text = textarea.value.trim();

    // Validation
    if (!text) {
        showNotification("Please enter a news article to analyze.", "warning");
        textarea.focus();
        return;
    }

    if (text.length < 10) {
        showNotification("Text is too short. Please enter at least 10 characters.", "warning");
        textarea.focus();
        return;
    }

    // Show loading state
    setLoadingState(true);
    hideResults();

    try {
        const response = await fetch(ENDPOINTS.predict, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ text: text }),
            signal: AbortSignal.timeout(30000) // 30s timeout
        });

        const data = await response.json();

        if (response.ok && data.status === "success") {
            displayResults(data);
            addToHistory(text, data);
            showNotification(
                `Analysis complete: ${data.prediction} (${data.confidence}% confidence)`,
                data.prediction === "REAL" ? "success" : "danger"
            );
        } else {
            throw new Error(data.error || "Unknown error occurred");
        }
    } catch (error) {
        console.error("Analysis failed:", error);

        if (error.name === "AbortError" || error.message.includes("timeout")) {
            showError("Request timed out. The server may be busy. Please try again.");
        } else if (error.message.includes("Failed to fetch") || error.message.includes("NetworkError")) {
            showError("Cannot connect to the API server. Make sure the backend is running on http://localhost:5000");
        } else {
            showError(error.message);
        }
    } finally {
        setLoadingState(false);
    }
}

// ============================================
// DISPLAY RESULTS
// ============================================
function displayResults(data) {
    const resultsSection = document.getElementById("resultsSection");
    const errorSection = document.getElementById("errorSection");

    // Hide error, show results
    errorSection.style.display = "none";
    resultsSection.style.display = "block";

    // Determine if fake or real
    const isFake = data.prediction === "FAKE";
    const headerClass = isFake ? "fake" : "real";

    // Update result header
    const resultHeader = document.getElementById("resultHeader");
    resultHeader.className = `result-header ${headerClass}`;

    // Update icon
    const resultIcon = document.getElementById("resultIcon");
    resultIcon.innerHTML = isFake
        ? '<i class="fas fa-times-circle"></i>'
        : '<i class="fas fa-check-circle"></i>';

    // Update label
    const resultLabel = document.getElementById("resultLabel");
    resultLabel.textContent = isFake ? "FAKE NEWS" : "REAL NEWS";

    // Animate confidence number
    const resultConfidence = document.getElementById("resultConfidence");
    animateNumber(resultConfidence, 0, data.confidence, 1000, "%");

    // Update probability bars with animation
    setTimeout(() => {
        document.getElementById("fakeProb").textContent = `${data.probabilities.FAKE}%`;
        document.getElementById("realProb").textContent = `${data.probabilities.REAL}%`;
        document.getElementById("fakeProbBar").style.width = `${data.probabilities.FAKE}%`;
        document.getElementById("realProbBar").style.width = `${data.probabilities.REAL}%`;
    }, 200);

    // Update stats
    document.getElementById("processingTime").textContent = `${data.processing_time_ms}ms`;
    document.getElementById("textLength").textContent = data.text_length ? data.text_length.toLocaleString() : "-";
    document.getElementById("tokensUsed").textContent = data.tokens_used
        ? `${data.tokens_used}/${data.max_tokens}`
        : "-";

    // Smooth scroll to results
    setTimeout(() => {
        resultsSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }, 100);
}

// ============================================
// ANIMATE NUMBERS
// ============================================
function animateNumber(element, start, end, duration, suffix = "") {
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);

        // Easing function (ease-out cubic)
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = start + (end - start) * eased;

        element.textContent = `${current.toFixed(1)}${suffix}`;

        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            element.textContent = `${end}${suffix}`;
        }
    }

    requestAnimationFrame(update);
}

// ============================================
// ERROR HANDLING
// ============================================
function showError(message) {
    const resultsSection = document.getElementById("resultsSection");
    const errorSection = document.getElementById("errorSection");
    const errorMessage = document.getElementById("errorMessage");

    resultsSection.style.display = "none";
    errorSection.style.display = "block";
    errorMessage.textContent = message;

    errorSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}

function hideResults() {
    document.getElementById("resultsSection").style.display = "none";
    document.getElementById("errorSection").style.display = "none";
}

// ============================================
// LOADING STATE
// ============================================
function setLoadingState(isLoading) {
    const analyzeBtn = document.getElementById("analyzeBtn");
    const btnLoader = document.getElementById("btnLoader");
    const btnText = analyzeBtn.querySelector("span");

    if (isLoading) {
        analyzeBtn.disabled = true;
        btnLoader.classList.add("show");
        btnText.textContent = "Analyzing...";
    } else {
        analyzeBtn.disabled = false;
        btnLoader.classList.remove("show");
        btnText.textContent = "Analyze Article";
    }
}

// ============================================
// SAMPLE TEXT LOADING
// ============================================
function loadSample(type) {
    const textarea = document.getElementById("newsInput");

    if (SAMPLE_TEXTS[type]) {
        textarea.value = SAMPLE_TEXTS[type];
        updateCharCount();

        // Flash animation
        textarea.style.borderColor = "#6366f1";
        setTimeout(() => {
            textarea.style.borderColor = "";
        }, 1000);

        showNotification(`Sample ${type} news loaded. Click "Analyze Article" to test.`, "info");
        textarea.focus();
    }
}

// ============================================
// INPUT MANAGEMENT
// ============================================
function clearInput() {
    const textarea = document.getElementById("newsInput");
    textarea.value = "";
    updateCharCount();
    hideResults();
    textarea.focus();
    showNotification("Input cleared.", "info");
}

function retryAnalysis() {
    hideResults();
    analyzeNews();
}

// ============================================
// ANALYSIS HISTORY
// ============================================
function addToHistory(text, result) {
    const historyItem = {
        id: Date.now(),
        text: text.substring(0, 150),
        prediction: result.prediction,
        confidence: result.confidence,
        timestamp: new Date().toLocaleString()
    };

    analysisHistory.unshift(historyItem);

    // Keep only last 20 items
    if (analysisHistory.length > 20) {
        analysisHistory = analysisHistory.slice(0, 20);
    }

    // Save to localStorage
    localStorage.setItem("analysisHistory", JSON.stringify(analysisHistory));

    // Render
    renderHistory();
}

function renderHistory() {
    const historySection = document.getElementById("historySection");
    const historyList = document.getElementById("historyList");

    if (analysisHistory.length === 0) {
        historySection.style.display = "none";
        return;
    }

    historySection.style.display = "block";

    historyList.innerHTML = analysisHistory
        .map(item => `
            <div class="history-item" onclick="loadFromHistory('${item.text.replace(/'/g, "\\'")}')">
                <span class="history-badge ${item.prediction.toLowerCase()}">${item.prediction}</span>
                <span class="history-text">${escapeHtml(item.text)}</span>
                <span class="history-confidence">${item.confidence}%</span>
            </div>
        `)
        .join("");
}

function clearHistory() {
    analysisHistory = [];
    localStorage.removeItem("analysisHistory");
    renderHistory();
    showNotification("History cleared.", "info");
}

function loadFromHistory(text) {
    const textarea = document.getElementById("newsInput");
    textarea.value = text;
    updateCharCount();
    textarea.focus();
}

// ============================================
// NOTIFICATION SYSTEM
// ============================================
function showNotification(message, type = "info") {
    // Remove existing notifications
    const existing = document.querySelector(".notification");
    if (existing) existing.remove();

    // Create notification
    const notification = document.createElement("div");
    notification.className = `notification notification-${type}`;

    const icons = {
        success: "fas fa-check-circle",
        danger: "fas fa-exclamation-circle",
        warning: "fas fa-exclamation-triangle",
        info: "fas fa-info-circle"
    };

    const colors = {
        success: "#10b981",
        danger: "#ef4444",
        warning: "#f59e0b",
        info: "#6366f1"
    };

    notification.innerHTML = `
        <i class="${icons[type]}"></i>
        <span>${message}</span>
    `;

    // Style
    Object.assign(notification.style, {
        position: "fixed",
        top: "80px",
        right: "20px",
        zIndex: "9999",
        display: "flex",
        alignItems: "center",
        gap: "10px",
        padding: "14px 24px",
        background: "rgba(30, 41, 59, 0.95)",
        backdropFilter: "blur(10px)",
        border: `1px solid ${colors[type]}40`,
        borderLeft: `4px solid ${colors[type]}`,
        borderRadius: "10px",
        color: "#e2e8f0",
        fontSize: "0.9rem",
        fontFamily: "'Inter', sans-serif",
        boxShadow: `0 10px 40px rgba(0,0,0,0.3), 0 0 20px ${colors[type]}20`,
        transform: "translateX(120%)",
        transition: "transform 0.4s cubic-bezier(0.4, 0, 0.2, 1)",
        maxWidth: "400px"
    });

    notification.querySelector("i").style.color = colors[type];

    document.body.appendChild(notification);

    // Slide in
    requestAnimationFrame(() => {
        notification.style.transform = "translateX(0)";
    });

    // Auto remove after 4 seconds
    setTimeout(() => {
        notification.style.transform = "translateX(120%)";
        setTimeout(() => notification.remove(), 400);
    }, 4000);
}

// ============================================
// UTILITY FUNCTIONS
// ============================================
function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// Smooth scroll for nav links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener("click", function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute("href"));
        if (target) {
            target.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }
    });
});