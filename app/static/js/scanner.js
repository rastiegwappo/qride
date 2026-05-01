/**
 * QR Scanner Module
 * Handles real-time QR code scanning, result display, and audio feedback
 */

// DOM Elements
const emptyState = document.getElementById("emptyState");
const scanResultContainer = document.getElementById("scanResultContainer");
const successResult = document.getElementById("successResult");
const unapprovedResult = document.getElementById("unapprovedResult");
const errorResult = document.getElementById("errorResult");
const manualInput = document.getElementById("manualQr");
const manualScanBtn = document.getElementById("manualScanBtn");
const beepSound = document.getElementById("beepSound");
const scannerStatus = document.getElementById("scannerStatus");
const statusText = document.getElementById("statusText");
const statusSpinner = document.getElementById("statusSpinner");

// State
let scanner = null;
let isRequestInFlight = false;
let lastScan = "";
let scannerReady = false;

/**
 * Secure Context Detection and Enforcement
 * Modern mobile browsers (Chrome, Safari) block camera access on insecure HTTP connections.
 * This function ensures the scanner only operates in a secure context.
 */
function checkSecureContext() {
  const isSecure = window.isSecureContext;
  const protocol = window.location.protocol;
  const hostname = window.location.hostname;
  
  // Check if running on localhost or HTTPS
  const isLocalhost = hostname === 'localhost' || hostname === '127.0.0.1' || hostname.startsWith('192.168.') || hostname.startsWith('10.') || hostname.startsWith('172.');
  const isHttps = protocol === 'https:';
  
  return {
    isSecure: isSecure || isLocalhost || isHttps,
    isLocalhost: isLocalhost,
    isHttps: isHttps,
    protocol: protocol,
    hostname: hostname
  };
}

/**
 * Display secure context warning and block camera access
 */
function showSecureContextWarning() {
  const readerDiv = document.getElementById('reader');
  const statusDiv = document.getElementById('scannerStatus');
  
  if (readerDiv) {
    readerDiv.innerHTML = `
      <div class="secure-context-warning">
        <div class="warning-icon">
          <i class="bi bi-shield-exclamation"></i>
        </div>
        <h5>🔒 Secure Connection Required</h5>
        <p class="text-muted mb-3">
          Camera access is blocked on insecure connections. 
          Modern browsers require HTTPS for camera functionality.
        </p>
        <div class="alert alert-warning">
          <strong>Solution:</strong> Use ngrok HTTPS tunnel
          <ol class="mt-2 mb-0 text-start">
            <li>Ensure ngrok is running: <code>ngrok http 5000</code></li>
            <li>Copy the HTTPS URL from ngrok output</li>
            <li>Open that HTTPS URL on your mobile device</li>
          </ol>
        </div>
        <div class="mt-3">
          <small class="text-muted">
            <i class="bi bi-info-circle"></i> 
            Current: ${window.location.protocol}//${window.location.hostname}
          </small>
        </div>
      </div>
    `;
    readerDiv.style.padding = '2rem';
    readerDiv.style.textAlign = 'center';
  }
  
  if (statusDiv) {
    statusDiv.className = 'alert alert-danger';
    statusDiv.innerHTML = `
      <i class="bi bi-exclamation-triangle"></i>
      <strong>Camera Blocked:</strong> Insecure connection detected. Use HTTPS (ngrok) for camera access.
    `;
  }
  
  // Disable the scanner initialization
  scannerReady = false;
}

/**
 * Validate secure context before allowing camera access
 * Returns true if camera can be used, false otherwise
 */
function validateSecureContext() {
  const context = checkSecureContext();
  
  if (!context.isSecure) {
    console.warn('Secure Context Violation: Camera access blocked on insecure connection.');
    console.warn('Current protocol:', context.protocol);
    console.warn('Required: HTTPS or localhost');
    showSecureContextWarning();
    return false;
  }
  
  console.log('Secure Context Validated:', {
    protocol: context.protocol,
    hostname: context.hostname,
    isSecure: context.isSecure
  });
  return true;
}

// Run secure context check on page load
document.addEventListener('DOMContentLoaded', function() {
  // Check secure context immediately
  if (!validateSecureContext()) {
    console.error('Camera access blocked: Secure context required');
    // Still allow manual input as fallback
  }
});

/**
 * Play beep sound with fallback to Web Audio API
 */
function playBeep() {
  // Try to play the audio file first
  const audioElement = document.getElementById("beepSound");
  if (audioElement) {
    audioElement.currentTime = 0;
    audioElement
      .play()
      .catch(() => {
        // Fallback to Web Audio API if audio file fails
        playBeepWebAudio();
      });
  } else {
    playBeepWebAudio();
  }
}

/**
 * Generate and play beep sound using Web Audio API
 */
function playBeepWebAudio() {
  try {
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();

    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);

    oscillator.frequency.value = 800; // Hz
    oscillator.type = "sine";

    gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.15);

    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.15);
  } catch (error) {
    console.warn("Could not play beep sound:", error);
  }
}

/**
 * Show scanner animation during processing
 */
function showScannerAnimation() {
  const scannerOverlay = document.querySelector(".scanner-overlay");
  if (scannerOverlay) {
    scannerOverlay.classList.add("scanning");
    setTimeout(() => {
      scannerOverlay.classList.remove("scanning");
    }, 600);
  }
}

/**
 * Update scanner status message
 */
function updateScannerStatus(message, isError = false) {
  statusText.textContent = message;
  if (isError) {
    scannerStatus.classList.remove("alert-info");
    scannerStatus.classList.add("alert-danger");
    statusSpinner.style.display = "none";
  } else {
    scannerStatus.classList.add("alert-info");
    scannerStatus.classList.remove("alert-danger");
    statusSpinner.style.display = "inline-block";
  }
}

/**
 * Clear result display
 */
function clearResults() {
  emptyState.style.display = "block";
  scanResultContainer.style.display = "none";
  successResult.style.display = "none";
  unapprovedResult.style.display = "none";
  errorResult.style.display = "none";
}

/**
 * Display success result with driver information
 */
function displaySuccessResult(driver) {
  emptyState.style.display = "none";
  scanResultContainer.style.display = "block";
  successResult.style.display = "block";
  unapprovedResult.style.display = "none";
  errorResult.style.display = "none";

  document.getElementById("resultName").textContent = driver.name;
  document.getElementById("resultLicense").textContent = driver.license_number;
  document.getElementById("resultAddress").textContent = driver.address;
  document.getElementById("resultContact").textContent = driver.contact_number;

  // Add animation
  successResult.style.animation = "none";
  setTimeout(() => {
    successResult.style.animation = "slideInUp 0.4s ease-out";
  }, 10);
}

/**
 * Display unapproved driver result
 */
function displayUnapprovedResult(driver, message) {
  emptyState.style.display = "none";
  scanResultContainer.style.display = "block";
  successResult.style.display = "none";
  unapprovedResult.style.display = "block";
  errorResult.style.display = "none";

  document.getElementById("unapprovedName").textContent = driver.name;
  document.getElementById("unapprovedLicense").textContent = driver.license_number;
  document.getElementById("unapprovedStatus").textContent = driver.status;
  document.getElementById("unapprovedMessage").textContent = message;

  // Add animation
  unapprovedResult.style.animation = "none";
  setTimeout(() => {
    unapprovedResult.style.animation = "slideInUp 0.4s ease-out";
  }, 10);
}

/**
 * Display error result
 */
function displayErrorResult(message) {
  emptyState.style.display = "none";
  scanResultContainer.style.display = "block";
  successResult.style.display = "none";
  unapprovedResult.style.display = "none";
  errorResult.style.display = "block";

  document.getElementById("errorMessage").textContent = message;

  // Add animation
  errorResult.style.animation = "none";
  setTimeout(() => {
    errorResult.style.animation = "slideInUp 0.4s ease-out";
  }, 10);
}

/**
 * Add keyframe animations to the document
 */
function initializeAnimations() {
  const style = document.createElement("style");
  style.textContent = `
    @keyframes slideInUp {
      from {
        opacity: 0;
        transform: translateY(20px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @keyframes scannerLineScan {
      0% {
        top: 0;
        opacity: 1;
      }
      50% {
        opacity: 0.7;
      }
      100% {
        top: 100%;
        opacity: 1;
      }
    }

    .scanner-overlay.scanning .scanner-line {
      animation: scannerLineScan 0.6s ease-in-out !important;
    }

    @keyframes pulse {
      0%, 100% {
        opacity: 1;
      }
      50% {
        opacity: 0.5;
      }
    }

    .scanner-frame {
      animation: pulse 2s infinite;
    }
  `;
  document.head.appendChild(style);
}

/**
 * Verify QR data by sending it to the backend
 */
async function verifyQrData(qrData) {
  if (isRequestInFlight) return;
  if (!qrData.trim()) {
    displayErrorResult("Please enter a valid QR code.");
    return;
  }

  isRequestInFlight = true;
  showScannerAnimation();
  updateScannerStatus("Verifying driver...");

  try {
    const response = await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ qr_data: qrData }),
    });

    const payload = await response.json();

    if (payload.ok === true) {
      // Success
      playBeep();
      displaySuccessResult(payload.driver);
      updateScannerStatus("✓ Driver verified successfully!");
      stopScanner();
    } else {
      // Unapproved driver or error
      if (payload.driver) {
        displayUnapprovedResult(payload.driver, payload.message);
        updateScannerStatus("⚠ Driver not authorized", true);
      } else {
        displayErrorResult(payload.message || "Unable to verify driver.");
        updateScannerStatus("✗ Verification failed", true);
      }
    }
  } catch (error) {
    displayErrorResult(
      "Unable to connect to the server. Check your internet connection."
    );
    updateScannerStatus("✗ Connection error", true);
    console.error("Scan error:", error);
  } finally {
    isRequestInFlight = false;
  }
}

/**
 * Stop the scanner
 */
function stopScanner() {
  if (scanner) {
    try {
      scanner.stop();
    } catch (error) {
      console.warn("Error stopping scanner:", error);
    }
  }
}

/**
 * Restart the scanner
 */
function restartScanner() {
  lastScan = "";
  clearResults();
  updateScannerStatus("Initializing camera...");
  if (scanner && !scannerReady) {
    initializeScanner();
  } else {
    updateScannerStatus("✓ Camera ready");
  }
}

/**
 * Handle successful QR code scan
 */
function onScanSuccess(decodedText) {
  if (!decodedText || decodedText === lastScan) return;
  lastScan = decodedText;
  verifyQrData(decodedText);
}

/**
 * Handle scanner error
 */
function onScanError(error) {
  // Silently ignore permission and initialization errors
  if (error && error.name && error.name !== "QuagsireQRNotFoundError") {
    console.debug("Scanner error:", error);
  }
}

/**
 * Initialize the QR code scanner
 * Only initializes if secure context is validated
 */
function initializeScanner() {
  // First validate secure context before allowing camera access
  if (!validateSecureContext()) {
    updateScannerStatus(
      "⚠ Camera blocked: Use HTTPS (ngrok) or localhost",
      true
    );
    return;
  }
  
  if (!window.Html5QrcodeScanner) {
    updateScannerStatus(
      "⚠ Scanner library not loaded. Using manual input only.",
      true
    );
    return;
  }

  try {
    scanner = new Html5QrcodeScanner(
      "reader",
      {
        fps: 10,
        qrbox: { width: 250, height: 250 },
        rememberLastUsedCamera: true,
        showTorchButtonIfSupported: true,
        showZoomSliderIfSupported: true,
        aspectRatio: 1,
      },
      false
    );

    scanner.render(onScanSuccess, onScanError);
    scannerReady = true;
    updateScannerStatus("✓ Camera ready");
  } catch (error) {
    console.error("Failed to initialize scanner:", error);
    updateScannerStatus(
      "⚠ Camera not available. Using manual input only.",
      true
    );
  }
}

/**
 * Setup event listeners for manual input
 */
function setupEventListeners() {
  manualScanBtn.addEventListener("click", () => {
    const val = manualInput.value.trim();
    verifyQrData(val);
  });

  manualInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      manualScanBtn.click();
    }
  });

  // Scan Again buttons
  document.querySelectorAll("[id^='scanAgainBtn']").forEach((btn) => {
    btn.addEventListener("click", restartScanner);
  });
}

/**
 * Initialize the entire scanner page
 */
function initScannerPage() {
  initializeAnimations();
  setupEventListeners();
  initializeScanner();

  // Auto-focus manual input on load for accessibility
  manualInput.focus();
}

// Initialize when DOM is ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initScannerPage);
} else {
  initScannerPage();
}
