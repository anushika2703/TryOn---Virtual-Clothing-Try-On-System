(() => {
  const $ = (id) => document.getElementById(id);
  const video = $("webcamVideo"), canvas = $("captureCanvas"), ctx = canvas.getContext("2d");
  const preview = $("outputPreview"), placeholder = $("stagePlaceholder"), stage = $("stage");
  const photoInput = $("photoUploadInput"), list = $("garmentList");
  let stream = null, mode = "camera", selectedGarment = null, uploadedData = null;
  let busy = false, timer = null, lastFrameAt = 0, generation = 0;
  let pendingImage=null

  function setStatus(text) { $("statusMessage").textContent = text; }
  function showOutput(data) {
    preview.src = data; stage.classList.add("has-output"); placeholder.classList.add("hidden");
  }
  function showEmpty(message) {
    stage.classList.remove("has-output"); placeholder.classList.remove("hidden");
    preview.removeAttribute("src"); setStatus(message);
  }
  function setPose(text, active=false) {
    $("poseBadge").innerHTML = `<i></i> ${text}`;
    $("poseBadge").style.color = active ? "#e6e8d9" : "#e5c9a9";
  }
  async function loadGarments() {
    try {
      const res = await fetch("/api/garments");
      if (!res.ok) throw new Error("Could not load wardrobe");
      const {garments} = await res.json();
      $("garmentCount").textContent = `${String(garments.length).padStart(2,"0")} PIECES`;
      list.innerHTML = "";
      garments.forEach(item => {
        const card = document.createElement("button");
        card.type = "button"; card.className = "garment-card"; card.dataset.id = item.id;
        const thumb = document.createElement("div"); thumb.className = "garment-thumb";
        const img = document.createElement("img"); img.src = item.thumbnail; img.alt = item.name;
        const name = document.createElement("div"); name.className = "g-name"; name.textContent = item.name;
        const cat = document.createElement("div"); cat.className = "g-cat"; cat.textContent = item.category;
        thumb.append(img); card.append(thumb,name,cat);
        card.addEventListener("click", () => chooseGarment(item.id));
        list.append(card);
      });
    } catch (e) { list.innerHTML = '<div class="loading-card">Wardrobe unavailable. Refresh to retry.</div>'; }
  }
  function chooseGarment(id) {
    selectedGarment = id;
    document.querySelectorAll(".garment-card").forEach(c => c.classList.toggle("selected", c.dataset.id === id));
    if (mode === "upload" && uploadedData) processImage(uploadedData, true);
  }
  function stopCamera() {
    if (timer) { clearInterval(timer); timer = null; }
    if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }
    video.srcObject = null;
  }
  async function startCamera() {
    stopCamera(); mode = "camera"; updateTabs();
    if (!navigator.mediaDevices?.getUserMedia) {
      showEmpty("Camera access needs localhost or HTTPS. You can upload a photo instead."); return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio:false, video:{width:{ideal:640},height:{ideal:480},facingMode:"user"}
      });
      video.srcObject = stream; await video.play();
      showOutput(""); preview.style.display = "block";
      $("stageTitle").textContent = "LIVE FITTING ROOM";
      setPose("POSE: SEARCHING");
      timer = setInterval(cameraTick, 120);
    } catch (err) {
      stopCamera();
      showEmpty(err.name === "NotAllowedError"
        ? "Camera permission was blocked. Allow camera access in your browser, or upload a photo."
        : "We couldn't find a camera. Connect a webcam or upload a photo.");
    }
  }
  function updateTabs() {
    $("cameraModeBtn").classList.toggle("active", mode === "camera");
    $("uploadModeBtn").classList.toggle("active", mode === "upload");
  }
  async function cameraTick() {
    if (busy || mode !== "camera" || video.readyState < 2 || performance.now()-lastFrameAt < 100) return;
    lastFrameAt = performance.now();
    canvas.width = video.videoWidth || 640; canvas.height = video.videoHeight || 480;
    ctx.save(); ctx.translate(canvas.width,0); ctx.scale(-1,1);
    ctx.drawImage(video,0,0,canvas.width,canvas.height); ctx.restore();
    await processImage(canvas.toDataURL("image/jpeg",0.78), false);
  }
  async function processImage(dataUrl, isStatic) {
    if (busy){
      pendingImage= {dataUrl, isStatic};
      return;
    } 
    busy = true; const thisGeneration = generation;
    try {
      const res = await fetch("/api/process_frame", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({
          image:dataUrl, garment_id:selectedGarment,
          show_landmarks:$("showLandmarksToggle").checked,
          scale:Number($("scaleSlider").value), is_static:isStatic
        })
      });
      const result = await res.json();
      if (thisGeneration !== generation) return;
      if (!res.ok) throw new Error(result.error || "Frame processing failed");
      showOutput(result.image);
      setPose(result.detected ? (result.cached_pose ? "POSE: STABILIZED" : "POSE: LOCKED") : "POSE: SEARCHING", result.detected);
      $("latencyBadge").textContent = `${result.latency_ms} MS`;
      if (!result.detected) setStatus(result.message || "Move into view and show your shoulders.");
    } catch (err) {
      console.error(err);
      if (mode === "upload") showEmpty(err.message);
      else setPose("POSE: RETRYING");
    } 
    finally {
      busy = false;

      if (pendingImage) {
        const next = pendingImage;
        pendingImage = null;
        processImage(next.dataUrl, next.isStatic);
      }
    }
  }
  function choosePhoto() { photoInput.click(); }
  $("enableCameraBtn").addEventListener("click", startCamera);
  $("choosePhotoBtn").addEventListener("click", choosePhoto);
  $("cameraModeBtn").addEventListener("click", startCamera);
  $("uploadModeBtn").addEventListener("click", () => {
    mode = "upload"; stopCamera(); updateTabs(); $("stageTitle").textContent = "PHOTO FITTING ROOM"; choosePhoto();
  });
  
async function prepareUploadedPhoto(file) {
    const imageURL = URL.createObjectURL(file);

    try {
        const img = new Image();

        await new Promise((resolve, reject) => {
            img.onload = resolve;
            img.onerror = () => reject(new Error("Unable to read this image."));
            img.src = imageURL;
        });

        // Resize large photos before sending them to Flask.
        const maxDimension = 1280;
        const ratio = Math.min(
            1,
            maxDimension / Math.max(img.width, img.height)
        );

        const uploadCanvas = document.createElement("canvas");
        uploadCanvas.width = Math.round(img.width * ratio);
        uploadCanvas.height = Math.round(img.height * ratio);

        const uploadContext = uploadCanvas.getContext("2d");
        uploadContext.drawImage(
            img, 0, 0,
            uploadCanvas.width,
            uploadCanvas.height
        );

        return uploadCanvas.toDataURL("image/jpeg", 0.85);

    } finally {
        URL.revokeObjectURL(imageURL);
    }
}

photoInput.addEventListener("change", async (e) => {
    const file = e.target.files?.[0];

    if (!file) return;

    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
        showEmpty("Please select a JPG, PNG or WEBP image.");
        photoInput.value = "";
        return;
    }

    if (file.size > 20 * 1024 * 1024) {
        showEmpty("Please choose an image smaller than 20 MB.");
        photoInput.value = "";
        return;
    }

    mode = "upload";
    updateTabs();
    $("stageTitle").textContent = "PHOTO FITTING ROOM";
    setStatus("Preparing your photo...");

    try {
        uploadedData = await prepareUploadedPhoto(file);
        await processImage(uploadedData, true);
    } catch (error) {
        console.error("Photo upload error:", error);
        showEmpty(error.message || "Unable to process this photo.");
    } finally {
        photoInput.value = "";
    }
});

  $("showLandmarksToggle").addEventListener("change", () => {
    if (mode === "upload" && uploadedData) processImage(uploadedData,true);
  });
  $("scaleSlider").addEventListener("input", () => {
    $("scaleValue").textContent = `${Math.round(Number($("scaleSlider").value)*100)}%`;
    if (mode === "upload" && uploadedData) processImage(uploadedData,true);
  });
  $("removeGarmentBtn").addEventListener("click", () => chooseGarment(null));
  $("resetCameraBtn").addEventListener("click", async () => {
    generation++; busy = false; selectedGarment = null;
    document.querySelectorAll(".garment-card").forEach(c => c.classList.remove("selected"));
    $("scaleSlider").value = "1"; $("scaleValue").textContent = "100%";
    try { await fetch("/api/reset",{method:"POST"}); } catch (_) {}
    if (mode === "camera") startCamera();
    else if (uploadedData) processImage(uploadedData,true);
    else showEmpty("Enable your camera or upload a full-body photo to begin.");
  });
  window.addEventListener("beforeunload", stopCamera);
  loadGarments();
})();
