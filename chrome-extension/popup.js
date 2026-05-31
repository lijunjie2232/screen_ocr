(function() {
  const elements = {
    serverUrl: document.getElementById('server-url'),
    connectionIndicator: document.getElementById('connection-indicator'),
    modelName: document.getElementById('model-name'),
    hideDuringCapture: document.getElementById('hide-during-capture'),
    showDebugLog: document.getElementById('show-debug-log'),
    autoCopyResult: document.getElementById('auto-copy-result'),
    debugLogContainer: document.getElementById('debug-log-container'),
    debugLog: document.getElementById('debug-log'),
    captureBtn: document.getElementById('capture-btn'),
    pasteFileBtn: document.getElementById('paste-file-btn'),
    pasteClipboardBtn: document.getElementById('paste-clipboard-btn'),
    fileInput: document.getElementById('file-input'),
    imageContainer: document.getElementById('image-container'),
    dropZone: document.getElementById('drop-zone'),
    previewImage: document.getElementById('preview-image'),
    clearBtn: document.getElementById('clear-btn'),
    resultContainer: document.getElementById('result-container'),
    placeholder: document.getElementById('placeholder'),
    resultText: document.getElementById('result-text'),
    copyBtn: document.getElementById('copy-btn'),
    loading: document.getElementById('loading'),
    statusText: document.getElementById('status-text')
  };

  let currentImage = null;
  let isProcessing = false;
  let captureCheckInterval = null;
  let isCapturing = false;

  function init() {
    loadServerUrl();
    loadModelName();
    loadHideDuringCapture();
    loadShowDebugLog();
    loadAutoCopyResult();
    checkConnection();
    setupEventListeners();
    checkForStoredImage();
  }

  function loadServerUrl() {
    const saved = localStorage.getItem('ocr_server_url');
    if (saved) {
      elements.serverUrl.value = saved;
    }
  }

  function saveServerUrl() {
    localStorage.setItem('ocr_server_url', elements.serverUrl.value);
  }

  function loadModelName() {
    const saved = localStorage.getItem('ocr_model_name');
    if (saved) {
      elements.modelName.value = saved;
    }
  }

  function saveModelName() {
    localStorage.setItem('ocr_model_name', elements.modelName.value);
  }

  function loadHideDuringCapture() {
    const saved = localStorage.getItem('ocr_hide_during_capture');
    if (saved !== null) {
      elements.hideDuringCapture.checked = saved === 'true';
    }
  }

  function saveHideDuringCapture() {
    localStorage.setItem('ocr_hide_during_capture', elements.hideDuringCapture.checked);
  }

  function loadShowDebugLog() {
    const saved = localStorage.getItem('ocr_show_debug_log');
    if (saved !== null) {
      elements.showDebugLog.checked = saved === 'true';
      if (saved === 'true') {
        elements.debugLogContainer.hidden = false;
      }
    }
  }

  function saveShowDebugLog() {
    localStorage.setItem('ocr_show_debug_log', elements.showDebugLog.checked);
    elements.debugLogContainer.hidden = !elements.showDebugLog.checked;
  }

  function loadAutoCopyResult() {
    const saved = localStorage.getItem('ocr_auto_copy_result');
    if (saved !== null) {
      elements.autoCopyResult.checked = saved === 'true';
    }
  }

  function saveAutoCopyResult() {
    localStorage.setItem('ocr_auto_copy_result', elements.autoCopyResult.checked);
  }

  function debugLog(message) {
    const timestamp = new Date().toISOString().split('T')[1].slice(0, 8);
    const logEntry = `[${timestamp}] ${message}`;
    elements.debugLog.textContent += logEntry + '\n';
    elements.debugLogContainer.scrollTop = elements.debugLogContainer.scrollHeight;
  }

  function clearDebugLog() {
    elements.debugLog.textContent = '';
  }

  function setupEventListeners() {
    elements.serverUrl.addEventListener('change', () => {
      saveServerUrl();
      checkConnection();
    });

    elements.modelName.addEventListener('change', () => {
      saveModelName();
    });

    elements.hideDuringCapture.addEventListener('change', () => {
      saveHideDuringCapture();
    });

    elements.showDebugLog.addEventListener('change', () => {
      saveShowDebugLog();
    });

    elements.autoCopyResult.addEventListener('change', () => {
      saveAutoCopyResult();
    });

    elements.captureBtn.addEventListener('click', startCapture);
    elements.pasteFileBtn.addEventListener('click', () => elements.fileInput.click());
    elements.pasteClipboardBtn.addEventListener('click', pasteFromClipboard);
    elements.fileInput.addEventListener('change', handleFileSelect);

    elements.clearBtn.addEventListener('click', clearImage);
    elements.copyBtn.addEventListener('click', copyResult);

    elements.dropZone.addEventListener('dragover', handleDragOver);
    elements.dropZone.addEventListener('dragleave', handleDragLeave);
    elements.dropZone.addEventListener('drop', handleDrop);
  }

  async function checkForStoredImage() {
    try {
      const pendingResult = await chrome.storage.local.get(['pendingImage', 'pendingImageTimestamp']);
      if (pendingResult.pendingImage && pendingResult.pendingImageTimestamp) {
        const age = Date.now() - pendingResult.pendingImageTimestamp;
        if (age < 60000) {
          const img = new Image();
          img.onload = async () => {
            currentImage = img;
            showImage(pendingResult.pendingImage);
            await chrome.storage.local.remove(['pendingImage', 'pendingImageTimestamp']);
            await chrome.storage.local.set({
              lastImage: pendingResult.pendingImage,
              lastResult: null
            });
            processImage(img);
          };
          img.src = pendingResult.pendingImage;
          return;
        } else {
          await chrome.storage.local.remove(['pendingImage', 'pendingImageTimestamp']);
        }
      }

      const lastResult = await chrome.storage.local.get(['lastImage', 'lastResult']);
      if (lastResult.lastImage) {
        const img = new Image();
        img.onload = () => {
          currentImage = img;
          showImage(lastResult.lastImage);
          if (lastResult.lastResult) {
            showResult(lastResult.lastResult);
          }
        };
        img.src = lastResult.lastImage;
      }
    } catch (e) {
      console.log('Error checking stored image:', e);
    }
  }

  async function checkConnection() {
    const serverUrl = elements.serverUrl.value;
    const modelName = elements.modelName.value.trim();
    clearDebugLog();
    debugLog(`[CHECK CONNECTION]`);
    debugLog(`URL: ${serverUrl}/v1/models`);
    debugLog(`Model: ${modelName}`);
    try {
      const response = await axios.get(`${serverUrl}/v1/models`, {
        timeout: 5000
      });
      debugLog(`Response Status: ${response.status}`);
      debugLog(`Response Data: ${JSON.stringify(response.data).substring(0, 500)}`);
      const data = response.data;
      const modelExists = data.data && data.data.some(m => m.id === modelName);
      if (modelExists) {
        setConnectionStatus('online');
        setStatus('Connected to server', 'success');
        debugLog(`Model "${modelName}" found!`);
      } else {
        setConnectionStatus('offline');
        setStatus(`Model "${modelName}" not found on server`, 'error');
        debugLog(`Model "${modelName}" NOT found in model list`);
      }
    } catch (e) {
      setConnectionStatus('offline');
      debugLog(`Error: ${e.message}`);
      if (e.response) {
        debugLog(`Response Status: ${e.response.status}`);
        debugLog(`Response Data: ${JSON.stringify(e.response.data)}`);
        setStatus(`Server error (${e.response.status})`, 'error');
      } else {
        setStatus('Cannot connect to server', 'error');
      }
    }
  }

  function setConnectionStatus(status) {
    elements.connectionIndicator.className = `indicator ${status}`;
  }

  function setStatus(text, type = '') {
    elements.statusText.textContent = text;
    elements.statusText.className = type;
  }

  function showLoading(show) {
    elements.loading.hidden = !show;
    isProcessing = show;
    elements.captureBtn.disabled = show;
    elements.pasteFileBtn.disabled = show;
    elements.pasteClipboardBtn.disabled = show;
  }

  function showImage(imgSrc) {
    elements.dropZone.hidden = true;
    elements.previewImage.src = imgSrc;
    elements.previewImage.hidden = false;
    elements.clearBtn.hidden = false;
  }

  function showResult(text) {
    elements.placeholder.hidden = true;
    elements.resultText.textContent = text;
    elements.resultText.hidden = false;
    elements.copyBtn.hidden = false;

    if (elements.autoCopyResult.checked && text) {
      navigator.clipboard.writeText(text).then(() => {
        setStatus('OCR completed (copied to clipboard)', 'success');
      }).catch(() => {
        setStatus('OCR completed', 'success');
      });
    }
  }

  function clearImage() {
    currentImage = null;
    elements.previewImage.src = '';
    elements.previewImage.hidden = true;
    elements.dropZone.hidden = false;
    elements.clearBtn.hidden = true;
    elements.placeholder.hidden = false;
    elements.resultText.hidden = true;
    elements.copyBtn.hidden = true;
    elements.resultText.textContent = '';
    setStatus('Ready');
  }

  function copyResult() {
    if (elements.resultText.textContent) {
      navigator.clipboard.writeText(elements.resultText.textContent)
        .then(() => setStatus('Copied to clipboard', 'success'))
        .catch(() => setStatus('Failed to copy', 'error'));
    }
  }

  function handleDragOver(e) {
    e.preventDefault();
    e.stopPropagation();
    elements.dropZone.classList.add('drag-over');
  }

  function handleDragLeave(e) {
    e.preventDefault();
    e.stopPropagation();
    elements.dropZone.classList.remove('drag-over');
  }

  function handleDrop(e) {
    e.preventDefault();
    e.stopPropagation();
    elements.dropZone.classList.remove('drag-over');

    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].type.startsWith('image/')) {
      loadImageFromFile(files[0]);
    }
  }

  function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
      loadImageFromFile(files[0]);
    }
    elements.fileInput.value = '';
  }

  function loadImageFromFile(file) {
    const reader = new FileReader();
    reader.onload = async (e) => {
      const img = new Image();
      img.onload = async () => {
        currentImage = img;
        showImage(e.target.result);
        await chrome.storage.local.set({
          lastImage: e.target.result,
          lastResult: null
        });
        processImage(img);
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
  }

  async function pasteFromClipboard() {
    try {
      const items = await navigator.clipboard.read();
      for (const item of items) {
        for (const type of item.types) {
          if (type.startsWith('image/')) {
            const blob = await item.getType(type);
            const url = URL.createObjectURL(blob);
            const img = new Image();
            img.onload = () => {
              currentImage = img;
              showImage(url);
              processImage(img);
            };
            img.src = url;
            return;
          }
        }
      }
      setStatus('No image found in clipboard', 'error');
    } catch (e) {
      setStatus('Cannot access clipboard', 'error');
    }
  }

  function startCapture() {
    setStatus('Starting capture...');
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (tabs[0]) {
        if (elements.hideDuringCapture.checked) {
          document.body.classList.add('capturing');
          isCapturing = true;
        }
        chrome.tabs.sendMessage(tabs[0].id, { action: 'startCapture' }, (response) => {
          if (chrome.runtime.lastError) {
            setStatus('Content script not loaded. Please refresh the page.', 'error');
            if (elements.hideDuringCapture.checked) {
              document.body.classList.remove('capturing');
              isCapturing = false;
            }
            return;
          }
          if (response && response.success) {
            setStatus('Select area to capture...');
            startPollingForImage();
          } else {
            setStatus('Failed to start capture', 'error');
            if (elements.hideDuringCapture.checked) {
              document.body.classList.remove('capturing');
              isCapturing = false;
            }
          }
        });
      }
    });
  }

  function startPollingForImage() {
    if (captureCheckInterval) {
      clearInterval(captureCheckInterval);
    }
    console.log('Started polling for pending image...');
    captureCheckInterval = setInterval(async () => {
      try {
        const result = await chrome.storage.local.get(['pendingImage', 'pendingImageTimestamp']);
        if (result.pendingImage && result.pendingImageTimestamp) {
          console.log('Pending image found in storage');
          clearInterval(captureCheckInterval);
          captureCheckInterval = null;
          await chrome.storage.local.remove(['pendingImage', 'pendingImageTimestamp']);

          if (isCapturing) {
            document.body.classList.remove('capturing');
            isCapturing = false;
          }

          const img = new Image();
          img.onload = () => {
            console.log('Loaded image from storage');
            currentImage = img;
            showImage(result.pendingImage);
            processImage(img);
          };
          img.onerror = () => {
            console.error('Failed to load image from storage data URL');
            setStatus('Error: Failed to load captured image', 'error');
          };
          img.src = result.pendingImage;
        }
      } catch (e) {
        console.error('Polling error:', e);
      }
    }, 500);
  }

  async function processImage(img) {
    if (isProcessing) {
      console.warn('Already processing, skipping...');
      return;
    }
    
    console.log('--- OCR Process Started ---');
    showLoading(true);
    setStatus('Processing image...');
    setConnectionStatus('processing');

    try {
      const serverUrl = elements.serverUrl.value.trim().replace(/\/+$/, '');
      if (!serverUrl) {
        throw new Error('Server URL is empty');
      }

      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');

      let width = img.width;
      let height = img.height;
      const maxSize = 2048;

      if (width > maxSize || height > maxSize) {
        const ratio = Math.min(maxSize / width, maxSize / height);
        width = Math.floor(width * ratio);
        height = Math.floor(height * ratio);
      }

      canvas.width = width;
      canvas.height = height;
      ctx.drawImage(img, 0, 0, width, height);

      console.log(`Canvas prepared: ${width}x${height}`);

      const blob = await new Promise((resolve, reject) => {
        canvas.toBlob((b) => {
          if (b) resolve(b);
          else reject(new Error('Failed to create blob from canvas'));
        }, 'image/png');
      });
      
      const base64 = await blobToBase64(blob);
      console.log('Image converted to base64');

      const requestBody = {
        model: elements.modelName.value.trim() || 'glm-ocr:q8_0',
        messages: [
          {
            role: 'user',
            content: [
              {
                type: 'image_url',
                image_url: `data:image/png;base64,${base64}`
              },
              { type: 'text', text: 'Text Recognition:' }
            ],
            stream: false
          }
        ]
      };

      console.log(`Sending request to: ${serverUrl}/v1/chat/completions`);
      debugLog(`[OCR REQUEST]`);
      debugLog(`URL: ${serverUrl}/v1/chat/completions`);
      debugLog(`Model: ${requestBody.model}`);
      debugLog(`Messages: ${JSON.stringify(requestBody.messages).substring(0, 200)}...`);
      const response = await axios.post(`${serverUrl}/v1/chat/completions`, requestBody, {
        timeout: 60000,
        headers: {
          'Content-Type': 'application/json'
        }
      });

      const data = response.data;
      console.log('Response received successfully');
      debugLog(`[OCR RESPONSE]`);
      debugLog(`Status: ${response.status}`);
      debugLog(`Data: ${JSON.stringify(data).substring(0, 500)}`);
      const text = (data.choices?.[0]?.message?.content || '').trim();

      showResult(text);
      await chrome.storage.local.set({ lastResult: text });
      setConnectionStatus('online');
      setStatus(text ? 'OCR completed successfully' : 'No text found', text ? 'success' : '');
    } catch (e) {
      console.error('OCR Process Failed:', e);
      setConnectionStatus('offline');
      debugLog(`[OCR ERROR]`);
      debugLog(`Error: ${e.message}`);

      let errorMessage;
      if (e.code === 'ECONNABORTED' || e.message.includes('timeout')) {
        errorMessage = 'Request timed out (60s)';
      } else if (e.response) {
        debugLog(`Status: ${e.response.status}`);
        debugLog(`Data: ${JSON.stringify(e.response.data)}`);
        errorMessage = `Server error (${e.response.status})`;
      } else if (e.message.includes('Failed to fetch')) {
        errorMessage = 'Cannot connect to server (CORS or server offline)';
      } else {
        errorMessage = e.message;
      }

      setStatus(`Error: ${errorMessage}`, 'error');
    } finally {
      showLoading(false);
      console.log('--- OCR Process Finished ---');
    }
  }

  function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(reader.result.split(',')[1]);
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }

  init();
})();