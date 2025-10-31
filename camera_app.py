import streamlit as st
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageDraw, ImageFont
import numpy as np
import io
import os
import time
import cv2

# --------------------------------------------------
# Streamlit Camera App — Enhanced
# Features:
# - camera input & file upload
# - live preview of last photos (simple gallery)
# - filters: grayscale, sepia, blur, edge, invert
# - adjustments: brightness, contrast, sharpness
# - rotate & resize
# - add text watermark
# - download edited image
# --------------------------------------------------

st.set_page_config(page_title="CameraLab — Teddy's App", layout="wide")

APP_DIR = "./camera_app_data"
os.makedirs(APP_DIR, exist_ok=True)

st.header("📸 CameraLab — photo studio built with Streamlit")
st.write("Take a photo, upload one, edit with filters and adjustments, then download or save to your gallery.")

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("Input")
    uploaded = st.file_uploader("Upload an image", type=["png", "jpg", "jpeg"])
    cam_img = st.camera_input("Use your camera (mobile or laptop)")

    source = None
    if cam_img is not None:
        source = Image.open(cam_img)
    elif uploaded is not None:
        source = Image.open(uploaded)
    else:
        st.info("No image yet — take a photo or upload one.")

    if source is not None:
        st.image(source, caption="Original", use_column_width=True)

    st.markdown("---")
    if st.button("Save original to gallery") and source is not None:
        ts = int(time.time())
        path = os.path.join(APP_DIR, f"photo_{ts}.png")
        source.save(path)
        st.success(f"Saved to gallery as {os.path.basename(path)}")

with col2:
    st.subheader("Editor")
    if source is None:
        st.write("Waiting for an image...")
    else:
        img = source.convert("RGB")

        # Basic transforms
        st.write("**Transforms**")
        rotate = st.slider("Rotate (degrees)", -180, 180, 0)
        flip_h = st.checkbox("Flip horizontally")
        flip_v = st.checkbox("Flip vertically")
        resize_pct = st.slider("Resize (%)", 20, 200, 100)

        if rotate != 0:
            img = img.rotate(-rotate, expand=True)
        if flip_h:
            img = ImageOps.mirror(img)
        if flip_v:
            img = ImageOps.flip(img)
        if resize_pct != 100:
            w, h = img.size
            img = img.resize((int(w * resize_pct / 100), int(h * resize_pct / 100)))

        st.write("**Adjustments**")
        brightness = st.slider("Brightness", 0.2, 2.0, 1.0, 0.01)
        contrast = st.slider("Contrast", 0.2, 2.0, 1.0, 0.01)
        sharpness = st.slider("Sharpness", 0.0, 2.0, 1.0, 0.01)

        img = ImageEnhance.Brightness(img).enhance(brightness)
        img = ImageEnhance.Contrast(img).enhance(contrast)
        img = ImageEnhance.Sharpness(img).enhance(sharpness)

        st.write("**Filters**")
        filter_choice = st.selectbox("Choose a filter", ["None", "Grayscale", "Sepia", "Blur", "Edge Enhance", "Invert", "Posterize"]) 

        def apply_sepia(pil_img):
            arr = np.array(pil_img).astype(np.float32)
            r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
            tr = 0.393 * r + 0.769 * g + 0.189 * b
            tg = 0.349 * r + 0.686 * g + 0.168 * b
            tb = 0.272 * r + 0.534 * g + 0.131 * b
            sep = np.stack([tr, tg, tb], axis=-1)
            sep = np.clip(sep, 0, 255).astype(np.uint8)
            return Image.fromarray(sep)

        if filter_choice == "Grayscale":
            img = ImageOps.grayscale(img).convert("RGB")
        elif filter_choice == "Sepia":
            img = apply_sepia(img)
        elif filter_choice == "Blur":
            radius = st.slider("Blur radius", 1, 10, 2)
            img = img.filter(ImageFilter.GaussianBlur(radius=radius))
        elif filter_choice == "Edge Enhance":
            img = img.filter(ImageFilter.EDGE_ENHANCE)
        elif filter_choice == "Invert":
            img = ImageOps.invert(img)
        elif filter_choice == "Posterize":
            bits = st.slider("Posterize bits", 1, 8, 4)
            img = ImageOps.posterize(img, bits)

        st.write("**Watermark / Text**")
        add_text = st.checkbox("Add text watermark")
        if add_text:
            text = st.text_input("Watermark text", value="CameraLab")
            pos = st.selectbox("Position", ["bottom-right", "bottom-left", "top-right", "top-left", "center"]) 
            fontsize = st.slider("Font size", 12, 120, 36)
            opacity = st.slider("Opacity", 0.0, 1.0, 0.6)

            drawable = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype("arial.ttf", fontsize)
            except Exception:
                font = ImageFont.load_default()

            w, h = img.size
            tw, th = drawable.textsize(text, font=font)
            margin = int(min(w, h) * 0.03)
            if pos == "bottom-right":
                position = (w - tw - margin, h - th - margin)
            elif pos == "bottom-left":
                position = (margin, h - th - margin)
            elif pos == "top-right":
                position = (w - tw - margin, margin)
            elif pos == "top-left":
                position = (margin, margin)
            else:
                position = ((w - tw) // 2, (h - th) // 2)

            # Draw semi-transparent text
            txt_layer = Image.new("RGBA", img.size, (255,255,255,0))
            txt_draw = ImageDraw.Draw(txt_layer)
            txt_draw.text(position, text, font=font, fill=(255,255,255,int(255*opacity)))
            img = Image.alpha_composite(img.convert("RGBA"), txt_layer).convert("RGB")

        st.write("**Preview & Export**")
        st.image(img, caption="Edited", use_column_width=True)

        # Download
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        byte_im = buf.getvalue()

        st.download_button("Download PNG", data=byte_im, file_name="edited_photo.png", mime="image/png")

        if st.button("Save edited to gallery"):
            ts = int(time.time())
            path = os.path.join(APP_DIR, f"edited_{ts}.png")
            img.save(path)
            st.success(f"Saved edited image as {os.path.basename(path)}")

# Simple gallery viewer
st.markdown("---")
st.subheader("📂 Gallery")
cols = st.columns(4)
files = sorted([f for f in os.listdir(APP_DIR) if f.lower().endswith((".png", ".jpg", ".jpeg"))], reverse=True)
if not files:
    st.info("Your gallery is empty. Save photos to see them here.")
else:
    for i, fname in enumerate(files[:12]):
        with cols[i % 4]:
            path = os.path.join(APP_DIR, fname)
            st.image(path, use_column_width=True)
            if st.button(f"Delete {fname}", key=f"del_{fname}"):
                os.remove(path)
                st.experimental_rerun()

st.sidebar.title("About")
st.sidebar.write("Made with ❤️ — CameraLab. Quick features: camera input, filters, adjustments, watermark, gallery and download.")
st.sidebar.write("To run locally: `pip install streamlit pillow opencv-python-headless numpy` then `streamlit run camera_app.py`.")

# Footer
st.markdown("---")
st.write("Tips: For best camera support use a modern browser (Chrome/Edge/Firefox) on mobile or desktop. On some platforms camera access requires HTTPS.")
