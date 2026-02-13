"""
The Eye - Phase 1: Real-Time Theft Detection System
Main Streamlit Application
"""

import streamlit as st
import cv2
import numpy as np
from PIL import Image
from datetime import datetime
import time
import os
from detection import TheftDetector
from whatsapp_service import WhatsAppNotifier

# Page configuration
st.set_page_config(
    page_title="The Eye - Theft Detection System",
    page_icon="👁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'detector' not in st.session_state:
    st.session_state.detector = None
if 'notifier' not in st.session_state:
    st.session_state.notifier = None
if 'detection_active' not in st.session_state:
    st.session_state.detection_active = False
if 'last_alert_time' not in st.session_state:
    st.session_state.last_alert_time = {}
if 'detection_count' not in st.session_state:
    st.session_state.detection_count = 0
if 'frame_placeholder' not in st.session_state:
    st.session_state.frame_placeholder = None

def initialize_components():
    """Initialize detection and notification components"""
    try:
        if st.session_state.detector is None:
            with st.spinner("Loading YOLOv11 model..."):
                st.session_state.detector = TheftDetector()
                st.success("✅ Model loaded successfully!")
        
        if st.session_state.notifier is None:
            st.session_state.notifier = WhatsAppNotifier()
            
    except Exception as e:
        st.error(f"❌ Error initializing components: {str(e)}")
        st.info("💡 Make sure you've installed all requirements: pip install -r requirements.txt")

def main():
    """Main application"""
    st.title("👁️ The Eye - Real-Time Theft Detection System")
    st.markdown("**Phase 1: YOLOv11 + CCTV + WhatsApp Alerts**")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Camera selection
        camera_source = st.selectbox(
            "📹 Camera Source",
            ["Webcam (0)", "Webcam (1)", "CCTV RTSP URL", "Video File"],
            index=0
        )
        
        if camera_source == "CCTV RTSP URL":
            rtsp_url = st.text_input(
                "RTSP URL",
                placeholder="rtsp://user:pass@ip:port/stream",
                help="Enter your CCTV RTSP stream URL"
            )
            camera_input = rtsp_url if rtsp_url else None
        elif camera_source == "Video File":
            uploaded_file = st.file_uploader("Upload Video", type=['mp4', 'avi', 'mov'])
            camera_input = uploaded_file.name if uploaded_file else None
        else:
            camera_index = int(camera_source.split("(")[1].split(")")[0])
            camera_input = camera_index
        
        # Detection settings
        st.subheader("🔍 Detection Settings")
        confidence_threshold = st.slider(
            "Confidence Threshold",
            min_value=0.1,
            max_value=1.0,
            value=0.5,
            step=0.05,
            help="Minimum confidence for theft detection"
        )
        
        alert_cooldown = st.number_input(
            "Alert Cooldown (seconds)",
            min_value=10,
            max_value=300,
            value=60,
            step=10,
            help="Time between WhatsApp alerts for same detection"
        )
        
        # WhatsApp settings
        st.subheader("📱 WhatsApp Settings")
        enable_whatsapp = st.checkbox("Enable WhatsApp Alerts", value=True)
        
        if enable_whatsapp:
            management_number = st.text_input(
                "Management WhatsApp Number",
                placeholder="+254712345678",
                help="Include country code (e.g., +254 for Kenya)"
            )
            st.session_state.management_number = management_number if management_number else None
        else:
            st.session_state.management_number = None
        
        # Initialize button
        if st.button("🔄 Initialize System", type="primary"):
            initialize_components()
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📹 Live Detection Feed")
        frame_placeholder = st.empty()
        st.session_state.frame_placeholder = frame_placeholder
        
        # Control buttons
        col_start, col_stop, col_reset = st.columns(3)
        
        with col_start:
            start_button = st.button("▶️ Start Detection", type="primary", use_container_width=True)
        
        with col_stop:
            stop_button = st.button("⏹️ Stop Detection", use_container_width=True)
        
        with col_reset:
            reset_button = st.button("🔄 Reset", use_container_width=True)
        
        if start_button:
            if st.session_state.detector is None:
                st.warning("⚠️ Please initialize the system first!")
            else:
                st.session_state.detection_active = True
                st.success("✅ Detection started!")
        
        if stop_button:
            st.session_state.detection_active = False
            st.info("⏸️ Detection stopped")
        
        if reset_button:
            st.session_state.detection_count = 0
            st.session_state.last_alert_time = {}
            st.success("🔄 Statistics reset")
    
    with col2:
        st.subheader("📊 Statistics")
        
        st.metric("Total Detections", st.session_state.detection_count)
        
        st.subheader("🔔 Alert Status")
        if enable_whatsapp and st.session_state.management_number:
            st.success("✅ WhatsApp alerts enabled")
            st.caption(f"To: {st.session_state.management_number}")
        else:
            st.info("ℹ️ WhatsApp alerts disabled")
        
        st.subheader("📸 Recent Detections")
        if st.session_state.detection_count > 0:
            st.success(f"✅ {st.session_state.detection_count} theft incident(s) detected")
        else:
            st.info("No detections yet")
    
    # Detection loop
    if st.session_state.detection_active and st.session_state.detector:
        run_detection(camera_input, confidence_threshold, alert_cooldown)
    
    # Footer
    st.markdown("---")
    st.caption("**The Eye** - Phase 1 | YOLOv11 Real-Time Theft Detection | Built for Week 1 Deliverables")

def run_detection(camera_input, confidence_threshold, alert_cooldown):
    """Run real-time detection loop"""
    try:
        # Initialize camera
        if isinstance(camera_input, int):
            cap = cv2.VideoCapture(camera_input)
        elif isinstance(camera_input, str) and camera_input.startswith("rtsp"):
            cap = cv2.VideoCapture(camera_input)
        elif isinstance(camera_input, str):
            cap = cv2.VideoCapture(camera_input)
        else:
            st.error("❌ Invalid camera source")
            return
        
        if not cap.isOpened():
            st.error("❌ Could not open camera. Check your camera connection.")
            return
        
        # Detection loop
        while st.session_state.detection_active:
            ret, frame = cap.read()
            
            if not ret:
                st.warning("⚠️ Could not read frame from camera")
                break
            
            # Run detection
            results = st.session_state.detector.detect(
                frame,
                confidence=confidence_threshold
            )
            
            # Draw detections on frame
            annotated_frame = st.session_state.detector.draw_results(frame, results)
            
            # Check for theft detection
            if results and len(results) > 0:
                current_time = time.time()
                detection_id = "theft_detection"
                
                # Check cooldown
                if (detection_id not in st.session_state.last_alert_time or 
                    current_time - st.session_state.last_alert_time[detection_id] > alert_cooldown):
                    
                    st.session_state.detection_count += 1
                    st.session_state.last_alert_time[detection_id] = current_time
                    
                    # Send WhatsApp alert
                    if st.session_state.notifier and st.session_state.management_number:
                        alert_message = (
                            f"🚨 THEFT ALERT 🚨\n\n"
                            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                            f"Location: Camera Feed\n"
                            f"Confidence: {max([r['confidence'] for r in results]):.2%}\n"
                            f"Total Detections Today: {st.session_state.detection_count}\n\n"
                            f"Please check CCTV immediately!"
                        )
                        
                        try:
                            st.session_state.notifier.send_alert(
                                st.session_state.management_number,
                                alert_message
                            )
                            st.success(f"📱 WhatsApp alert sent to {st.session_state.management_number}")
                        except Exception as e:
                            st.warning(f"⚠️ Could not send WhatsApp alert: {str(e)}")
            
            # Display frame
            if st.session_state.frame_placeholder:
                # Convert BGR to RGB for Streamlit
                annotated_frame_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
                st.session_state.frame_placeholder.image(
                    annotated_frame_rgb,
                    channels="RGB",
                    use_container_width=True
                )
            
            # Small delay to prevent overwhelming the system
            time.sleep(0.03)  # ~30 FPS
        
        cap.release()
        
    except Exception as e:
        st.error(f"❌ Error in detection loop: {str(e)}")
        st.session_state.detection_active = False

if __name__ == "__main__":
    main()
