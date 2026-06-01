# MyOCR Application Specification

## 1. Project Overview

**Project Name:** MyOCR
**Project Type:** Desktop GUI Application
**Core Functionality:** A screen capture and image OCR tool that captures screenshots or accepts pasted images, sends them to a llama-server OCR model, and displays the recognized text alongside the source image.
**Target Users:** Users who need to extract text from images, screenshots, or pasted pictures using a local OCR model.

## 2. Technical Stack

- **Python Version:** 3.13
- **GUI Framework:** PySide6
- **UI Library:** Custom dark theme (Qt Palette + Stylesheets)
- **HTTP Client:** httpx
- **Screen Capture:** PySide6 QScreen.grabWindow() + mss fallback
- **Image Processing:** Pillow
- **OCR Backend:** llama-server (GLM-OCR-Q8_0.gguf model)

## 3. UI/UX Specification

### 3.1 Window Structure

- **Main Window:** Single window application
  - Minimum Size: 1000x700 pixels
  - Default Size: 1200x800 pixels
  - Resizable: Yes
- **Title:** "MyOCR - Image Text Recognition"

### 3.2 Layout Structure

```
┌─────────────────────────────────────────────────────────────────┐
│ [Header/Title Bar with Material Design]                        │
├─────────────────────────────────────────────────────────────────┤
│ [Toolbar]                                                       │
│ [📷 Capture Screen] [📁 Open File] [📋 Paste from Clipboard]    │
│ [Server: localhost:11434 ▼] [Status Indicator]                  │
├─────────────────────────────────────────────────────────────────┤
│                                    │                            │
│     [Image Display Area]           │     [OCR Result Panel]     │
│     - Shows captured/pasted       │     - Shows recognized     │
│       image                       │       text                 │
│     - Supports drag & drop        │     - Scrollable           │
│                                    │     - Copy button          │
│                                    │                            │
├─────────────────────────────────────────────────────────────────┤
│ [Status Bar: Connection status | Last action info]             │
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 Visual Design

**Color Palette (Custom Dark Theme):**
- Primary: #2196F3 (Blue)
- Primary Dark: #1976D2
- Accent: #FF5722 (Deep Orange)
- Background: #1E1E1E (Dark)
- Surface: #2D2D2D
- Text Primary: #FFFFFF
- Text Secondary: #B0B0B0
- Success: #4CAF50 (Green)
- Error: #F44336 (Red)
- Warning: #FFC107 (Amber)

**Typography:**
- Font Family: System default (Roboto on most systems)
- Title: 18px, Bold
- Body: 14px, Regular
- Caption: 12px, Regular

**Spacing System:**
- Base unit: 8px
- Margins: 16px
- Padding: 8px/16px
- Component spacing: 12px

### 3.4 Components

**Toolbar:**
- Capture Screen Button: Primary style, with camera/screenshot icon
- Open File Button: Secondary style, with folder icon
- Paste Button: Secondary style, with clipboard icon
- Server URL ComboBox: Editable, defaults to "http://localhost:11434"
- Status Indicator: Colored dot (green=connected, red=disconnected, amber=processing)

**Image Display Area:**
- Background: Slightly darker than surface (#252525)
- Border: 1px dashed #555 when empty
- Scrollbars: Auto-hide when not needed
- Drag & drop support: Highlight border when dragging over

**OCR Result Panel:**
- Header: "Recognized Text" label with Copy button
- Text Area: Plain text, selectable, scrollable
- Empty State: "No text recognized yet" placeholder

**Status Bar:**
- Left: Connection status text
- Right: Last action description

## 4. Functional Specification

### 4.1 Core Features

#### 4.1.1 Screen Capture (Selected Area Only)
- User clicks "Capture Screen" button
- Application minimizes
- A full-screen transparent overlay appears
- User draws a rectangle to select area
- Selected area is captured and displayed in image area
- OCR request is automatically sent to server
- Result is displayed in OCR result panel

#### 4.1.2 Open Image from File
- User clicks "Open File" button
- Native file dialog opens (filter: *.png, *.jpg, *.jpeg, *.bmp, *.gif)
- Selected image is displayed in image area
- OCR request is automatically sent to server
- Result is displayed in OCR result panel

#### 4.1.3 Paste from Clipboard
- User clicks "Paste from Clipboard" button OR presses Ctrl+V
- If clipboard contains image: Display in image area and send OCR
- If clipboard contains text: Display as plain text result
- If clipboard is empty: Show status message

#### 4.1.4 Drag & Drop
- User can drag image files directly onto the image display area
- Supported formats: PNG, JPG, JPEG, BMP, GIF
- Same behavior as Open File

### 4.2 OCR Processing

#### 4.2.1 API Integration
- Endpoint: POST to `{server_url}/completion`
- Request Body (JSON):
  ```json
  {
    "prompt": "[img-0]Extract all text from this image",
    "images": ["<base64_encoded_image>"]
  }
  ```
- Content-Type: application/json
- Timeout: 120 seconds
- Response: JSON with `content` field containing the recognized text

#### 4.2.2 Image Processing
- Convert input image to PNG format
- Encode to Base64
- Resize if larger than 4096x4096 (maintain aspect ratio)

#### 4.2.3 Error Handling
- Connection refused: Show "Cannot connect to server" in status
- Timeout: Show "OCR request timed out" in status
- Invalid response: Show "Invalid response from server" in status
- Display error in status bar with red indicator

### 4.3 User Interactions

| Action | Trigger | Result |
|--------|---------|--------|
| Capture Screen | Click toolbar button | Start screen capture mode |
| Select Area | Click & drag on overlay | Capture selected region |
| Open File | Click toolbar button | Open file dialog |
| Paste Image | Click toolbar button / Ctrl+V | Paste from clipboard |
| Drag & Drop | Drop file on image area | Load dropped image |
| Copy Result | Click copy button | Copy OCR text to clipboard |
| Change Server | Edit combo box | Update server URL |
| Clear | Press Escape | Cancel current operation |

### 4.4 Data Flow

```
User Action → Image Acquisition → Image Processing → API Request → Response Handling → Display Result
     ↓              ↓                    ↓                 ↓               ↓
  [Capture]    [Screen/File/        [Convert to        [POST to        [Parse JSON]
  [File Open]   Clipboard]           Base64]            llama-server]  [Display text]
  [Paste]                                                                  ↓
  [Drag/Drop]                                                        [Show in panel]
                                                                         [Copy button]
```

### 4.5 Key Modules

**main.py:**
- Main application window
- UI initialization with Qt-Material
- Signal/slot connections

**screen_capture.py:**
- Screen capture overlay window
- Region selection with mouse
- Returns selected QPixmap

**ocr_client.py:**
- HTTP client for llama-server
- Image to Base64 conversion
- Request formatting and response parsing

### 4.6 Edge Cases

1. **Server unreachable:** Display status message, allow retry
2. **Large image:** Auto-resize to prevent memory issues
3. **No text in image:** Display "No text found in image"
4. **Invalid image file:** Show error message
5. **Clipboard empty:** Show "Clipboard is empty"
6. **Clipboard has text only:** Display as OCR result directly
7. **User cancels capture:** Return to normal state
8. **OCR timeout:** Show timeout message, allow retry

## 5. Acceptance Criteria

### 5.1 Functional Criteria

- [ ] Application launches without errors
- [ ] Screen capture allows selecting a specific region
- [ ] Selected region is captured accurately
- [ ] File dialog opens and accepts image files
- [ ] Clipboard paste works for images
- [ ] Drag & drop loads image files
- [ ] OCR request is sent to configured server
- [ ] OCR result is displayed beside the image
- [ ] Copy button copies result to clipboard
- [ ] Server URL is configurable via combobox
- [ ] Status bar shows connection state
- [ ] All toolbar buttons have proper icons

### 5.2 Visual Criteria

- [ ] Dark theme applied via Qt-Material
- [ ] Image display area has visible border
- [ ] OCR result panel is scrollable
- [ ] Status indicator changes color based on state
- [ ] Buttons have proper Material Design styling
- [ ] Application is responsive during OCR processing

### 5.3 Error Handling Criteria

- [ ] Connection errors show user-friendly message
- [ ] Invalid images show error message
- [ ] Timeout errors are handled gracefully
- [ ] Empty states show placeholder text
