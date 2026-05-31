(function() {
  let selectionOverlay = null;
  let selectionBox = null;
  let isSelecting = false;
  let startX = 0;
  let startY = 0;
  let currentSelection = { x: 0, y: 0, width: 0, height: 0 };
  let overlayExists = false;

  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'startCapture') {
      if (!overlayExists) {
        startSelection();
        sendResponse({ success: true });
      } else {
        sendResponse({ success: false, error: 'Capture already in progress' });
      }
    }
    return true;
  });

  function startSelection() {
    overlayExists = true;
    createOverlay();
  }

  function createOverlay() {
    selectionOverlay = document.createElement('div');
    selectionOverlay.className = 'selection-overlay';
    document.body.appendChild(selectionOverlay);

    selectionBox = document.createElement('div');
    selectionBox.className = 'selection-box';
    selectionOverlay.appendChild(selectionBox);

    const info = document.createElement('div');
    info.className = 'selection-info';
    info.id = 'selection-info';
    info.textContent = '0 x 0';
    selectionBox.appendChild(info);

    const actions = document.createElement('div');
    actions.className = 'selection-actions';

    const confirmBtn = document.createElement('button');
    confirmBtn.className = 'confirm-btn';
    confirmBtn.textContent = 'Capture';
    confirmBtn.addEventListener('click', confirmCapture);

    const cancelBtn = document.createElement('button');
    cancelBtn.className = 'cancel-btn';
    cancelBtn.textContent = 'Cancel';
    cancelBtn.addEventListener('click', cancelSelection);

    actions.appendChild(confirmBtn);
    actions.appendChild(cancelBtn);
    selectionBox.appendChild(actions);

    selectionOverlay.addEventListener('mousedown', handleMouseDown);
    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  }

  function handleMouseDown(e) {
    if (e.target.classList.contains('selection-actions') ||
        e.target.classList.contains('confirm-btn') ||
        e.target.classList.contains('cancel-btn')) {
      return;
    }

    isSelecting = true;
    startX = e.clientX;
    startY = e.clientY;

    currentSelection = { x: startX, y: startY, width: 0, height: 0 };
    updateSelectionBox();
  }

  function handleMouseMove(e) {
    if (!isSelecting) return;

    const currentX = e.clientX;
    const currentY = e.clientY;

    currentSelection.x = Math.min(startX, currentX);
    currentSelection.y = Math.min(startY, currentY);
    currentSelection.width = Math.abs(currentX - startX);
    currentSelection.height = Math.abs(currentY - startY);

    updateSelectionBox();
  }

  function handleMouseUp(e) {
    isSelecting = false;
  }

  function updateSelectionBox() {
    selectionBox.style.left = `${currentSelection.x}px`;
    selectionBox.style.top = `${currentSelection.y}px`;
    selectionBox.style.width = `${currentSelection.width}px`;
    selectionBox.style.height = `${currentSelection.height}px`;

    const info = document.getElementById('selection-info');
    if (info) {
      info.textContent = `${currentSelection.width} x ${currentSelection.height}`;
    }
  }

  function cancelSelection() {
    cleanup();
  }

  async function confirmCapture() {
    if (currentSelection.width < 10 || currentSelection.height < 10) {
      alert('Please select an area larger than 10x10 pixels');
      return;
    }

    try {
      const imageData = await captureSelection();
      if (!imageData) {
        throw new Error('Failed to capture image');
      }
      await chrome.storage.local.set({
        pendingImage: imageData,
        pendingImageTimestamp: Date.now()
      });
      cleanup();
    } catch (e) {
      alert('Capture failed: ' + e.message);
    }
  }

  function captureSelection() {
    return new Promise((resolve, reject) => {
      chrome.runtime.sendMessage({ action: 'captureVisibleTab' }, (response) => {
        if (!response || !response.dataUrl) {
          reject(new Error('Failed to capture tab'));
          return;
        }

        const fullImage = new Image();
        fullImage.onload = () => {
          try {
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            const dpr = window.devicePixelRatio || 1;

            // The captureVisibleTab result is already at the correct scale for the screen
            // but we need to account for DPR when drawing to our canvas
            canvas.width = currentSelection.width * dpr;
            canvas.height = currentSelection.height * dpr;

            ctx.drawImage(
              fullImage,
              currentSelection.x * dpr,
              currentSelection.y * dpr,
              currentSelection.width * dpr,
              currentSelection.height * dpr,
              0,
              0,
              currentSelection.width * dpr,
              currentSelection.height * dpr
            );

            const imageData = canvas.toDataURL('image/png');
            resolve(imageData);
          } catch (e) {
            reject(e);
          }
        };
        fullImage.onerror = () => reject(new Error('Failed to load captured image'));
        fullImage.src = response.dataUrl;
      });
    });
  }

  function cleanup() {
    if (selectionOverlay) {
      selectionOverlay.remove();
      selectionOverlay = null;
      selectionBox = null;
    }
    overlayExists = false;
    isSelecting = false;
    currentSelection = { x: 0, y: 0, width: 0, height: 0 };

    document.removeEventListener('mousemove', handleMouseMove);
    document.removeEventListener('mouseup', handleMouseUp);
  }
})();