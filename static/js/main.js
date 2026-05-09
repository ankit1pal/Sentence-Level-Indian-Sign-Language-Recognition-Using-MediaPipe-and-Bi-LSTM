document.addEventListener('DOMContentLoaded', () => {
    
    // --- Prediction Page Logic ---
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const fileInput = document.getElementById('video-file');
            const file = fileInput.files[0];
            if (!file) return;
            
            const formData = new FormData();
            formData.append('file', file);
            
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
        });
        
        // Feedback Logic
        let currentPrediction = null;
        
        function displayResults(data) {
            currentPrediction = data;
            
            document.getElementById('results-container').classList.remove('hidden');
            document.getElementById('res-gloss').textContent = data.gloss;
            document.getElementById('res-sentence').textContent = data.sentence;
            document.getElementById('res-confidence').textContent = (data.confidence * 100).toFixed(2) + "%";
            
            const top3Ul = document.getElementById('res-top3');
            top3Ul.innerHTML = '';
            data.top_3.forEach(item => {
                const li = document.createElement('li');
                li.textContent = `${item.gloss} (${(item.confidence * 100).toFixed(2)}%)`;
                top3Ul.appendChild(li);
            });
            
            // Reset feedback UI
            document.getElementById('correction-form').classList.add('hidden');
            document.getElementById('feedback-status').textContent = '';
        }
        
        function showError(msg) {
            const errDiv = document.getElementById('error-message');
            errDiv.textContent = msg;
            errDiv.classList.remove('hidden');
        }
        
        document.getElementById('btn-correct').addEventListener('click', () => {
            submitFeedback(currentPrediction.gloss);
        });
        
        document.getElementById('btn-incorrect').addEventListener('click', () => {
            document.getElementById('correction-form').classList.remove('hidden');
        });
        
        document.getElementById('btn-submit-correction').addEventListener('click', () => {
            const correctedGloss = document.getElementById('corrected-gloss').value;
            if (!correctedGloss) {
                alert("Please select the correct gloss.");
                return;
            }
            submitFeedback(correctedGloss);
        });
        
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
