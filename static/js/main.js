document.addEventListener('DOMContentLoaded', () => {
    
    // --- Prediction Page Webcam Logic ---
    const btnStartCam = document.getElementById('btn-start-cam');
    const btnRecord = document.getElementById('btn-record');
    const btnStopTranslate = document.getElementById('btn-stop-translate');
    const webcamVideo = document.getElementById('webcam-video');
    const recordingIndicator = document.getElementById('recording-indicator');
    
    let mediaRecorder;
    let recordedChunks = [];
    let stream;
    
    if (btnStartCam) {
        btnStartCam.addEventListener('click', async () => {
            try {
                stream = await navigator.mediaDevices.getUserMedia({ video: true });
                webcamVideo.srcObject = stream;
                btnStartCam.classList.add('hidden');
                btnRecord.classList.remove('hidden');
            } catch (err) {
                showError("Could not access webcam. Please ensure permissions are granted.");
            }
        });
        
        btnRecord.addEventListener('click', () => {
            recordedChunks = [];
            mediaRecorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
            
            mediaRecorder.ondataavailable = function(e) {
                if (e.data.size > 0) {
                    recordedChunks.push(e.data);
                }
            };
            
            mediaRecorder.onstop = async function() {
                const blob = new Blob(recordedChunks, { type: 'video/webm' });
                const formData = new FormData();
                formData.append('file', blob, 'webcam_recording.webm');
                
                document.getElementById('loading').classList.remove('hidden');
                document.getElementById('error-message').classList.add('hidden');
                document.getElementById('results-container').classList.add('hidden');
                
                try {
                    const response = await fetch('/predict', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    
                    document.getElementById('loading').classList.add('hidden');
                    
                    if (response.ok) {
                        displayResults(result);
                    } else {
                        showError(result.error || "An error occurred during prediction.");
                    }
                } catch (err) {
                    document.getElementById('loading').classList.add('hidden');
                    showError("Network error or server is unreachable.");
                }
            };
            
            mediaRecorder.start();
            recordingIndicator.classList.remove('hidden');
            btnRecord.classList.add('hidden');
            btnStopTranslate.classList.remove('hidden');
        });
        
        btnStopTranslate.addEventListener('click', () => {
            if (mediaRecorder && mediaRecorder.state !== 'inactive') {
                mediaRecorder.stop();
                recordingIndicator.classList.add('hidden');
                btnStopTranslate.classList.add('hidden');
                btnRecord.classList.remove('hidden');
            }
        });
        
        // Listen for Enter key to stop and translate
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !btnStopTranslate.classList.contains('hidden')) {
                btnStopTranslate.click();
            }
        });
        
        // Feedback Logic
        let currentPrediction = null;
        
        function displayResults(data) {
            currentPrediction = data;
            
            document.getElementById('results-container').classList.remove('hidden');
            document.getElementById('res-sentence').textContent = data.sentence;
            
            // Reset feedback UI
            const correctionForm = document.getElementById('correction-form');
            if (correctionForm) correctionForm.classList.add('hidden');
            const feedbackStatus = document.getElementById('feedback-status');
            if (feedbackStatus) feedbackStatus.textContent = '';
        }
        
        function showError(msg) {
            const errDiv = document.getElementById('error-message');
            if (errDiv) {
                errDiv.textContent = msg;
                errDiv.classList.remove('hidden');
            }
        }
        
        const btnCorrect = document.getElementById('btn-correct');
        if (btnCorrect) {
            btnCorrect.addEventListener('click', () => {
                submitFeedback(currentPrediction.gloss);
            });
        }
        
        const btnIncorrect = document.getElementById('btn-incorrect');
        if (btnIncorrect) {
            btnIncorrect.addEventListener('click', () => {
                document.getElementById('correction-form').classList.remove('hidden');
            });
        }
        
        const btnSubmitCorrection = document.getElementById('btn-submit-correction');
        if (btnSubmitCorrection) {
            btnSubmitCorrection.addEventListener('click', () => {
                const correctedGloss = document.getElementById('corrected-gloss').value;
                if (!correctedGloss) {
                    alert("Please select the correct gloss.");
                    return;
                }
                submitFeedback(correctedGloss);
            });
        }
        
        async function submitFeedback(correctedGloss) {
            const payload = {
                video_filename: currentPrediction.video_filename,
                predicted_gloss: currentPrediction.gloss,
                confidence: currentPrediction.confidence,
                corrected_gloss: correctedGloss === currentPrediction.gloss ? null : correctedGloss
            };
            
            try {
                const response = await fetch('/feedback', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                
                const result = await response.json();
                const statusDiv = document.getElementById('feedback-status');
                if (response.ok) {
                    statusDiv.innerHTML = `<span class="success-text">Thank you for your feedback!</span>`;
                    document.getElementById('correction-form').classList.add('hidden');
                } else {
                    statusDiv.innerHTML = `<span class="error-text">${result.error}</span>`;
                }
            } catch (err) {
                document.getElementById('feedback-status').innerHTML = `<span class="error-text">Failed to submit feedback.</span>`;
            }
        }
    }
});

// --- Admin Page Logic ---
async function loadFeedback() {
    const tbody = document.getElementById('feedback-tbody');
    if (!tbody) return;
    
    try {
        const response = await fetch('/admin/feedback?status=pending');
        const data = await response.json();
        
        tbody.innerHTML = '';
        
        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7">No pending feedback found.</td></tr>';
            return;
        }
        
        data.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${item.id}</td>
                <td>${item.video_filename}</td>
                <td>${item.predicted_gloss}</td>
                <td>${item.corrected_gloss || '-'}</td>
                <td>${(item.confidence * 100).toFixed(1)}%</td>
                <td>${new Date(item.timestamp).toLocaleString()}</td>
                <td>
                    <button class="btn btn-success btn-sm" onclick="updateFeedbackStatus(${item.id}, 'approve')">Approve</button>
                    <button class="btn btn-danger btn-sm" onclick="updateFeedbackStatus(${item.id}, 'reject')">Reject</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error("Failed to load feedback", err);
    }
}

async function updateFeedbackStatus(id, action) {
    try {
        const response = await fetch(`/admin/feedback/${id}/${action}`, { method: 'POST' });
        if (response.ok) {
            loadFeedback(); // reload table
        } else {
            alert("Failed to update status");
        }
    } catch (err) {
        alert("Network error");
    }
}
