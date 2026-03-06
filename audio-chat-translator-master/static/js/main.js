// Main JavaScript file for Audio Chat Translator

// Utility functions
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// CSRF Token setup
const csrftoken = getCookie('csrftoken');

// Toast notification system
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast, {
        autohide: true,
        delay: 3000
    });
    
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '1050';
    document.body.appendChild(container);
    return container;
}

// Audio recording utilities
class AudioRecorder {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stream = null;
        this.isRecording = false;
    }
    
    async startRecording() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.mediaRecorder = new MediaRecorder(this.stream);
            this.audioChunks = [];
            
            this.mediaRecorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };
            
            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' });
                this.onStopCallback(audioBlob);
            };
            
            this.mediaRecorder.start();
            this.isRecording = true;
            
            return true;
        } catch (error) {
            console.error('Error starting recording:', error);
            throw error;
        }
    }
    
    stopRecording() {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
            this.stream.getTracks().forEach(track => track.stop());
            this.isRecording = false;
        }
    }
    
    onStop(callback) {
        this.onStopCallback = callback;
    }
    
    getRecordingDuration() {
        // This would need to be implemented with a timer
        return 0;
    }
}

// File upload utilities
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function validateAudioFile(file) {
    const validTypes = ['audio/mp3', 'audio/wav', 'audio/mpeg', 'audio/ogg', 'audio/m4a'];
    const maxSize = 50 * 1024 * 1024; // 50MB
    
    if (!validTypes.includes(file.type)) {
        throw new Error('Invalid file type. Please upload an audio file.');
    }
    
    if (file.size > maxSize) {
        throw new Error('File too large. Maximum size is 50MB.');
    }
    
    return true;
}

// API utilities
class ApiClient {
    constructor(baseUrl = '') {
        this.baseUrl = baseUrl;
    }
    
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken,
                ...options.headers
            }
        };
        
        const finalOptions = { ...defaultOptions, ...options };
        
        try {
            const response = await fetch(url, finalOptions);
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || `HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }
    
    async uploadFile(endpoint, file, additionalData = {}) {
        const formData = new FormData();
        formData.append('audio', file);
        
        Object.keys(additionalData).forEach(key => {
            formData.append(key, additionalData[key]);
        });
        
        return this.request(endpoint, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken
            },
            body: formData
        });
    }
    
    async getUsers() {
        return this.request('/api/users/');
    }
    
    async getMessages(userId) {
        return this.request(`/api/messages/${userId}/`);
    }
    
    async uploadAudio(audioFile, receiverId) {
        return this.uploadFile('/api/upload-audio/', audioFile, { receiver_id: receiverId });
    }
    
    async createChatRoom(userId) {
        return this.request('/api/create-room/', {
            method: 'POST',
            body: JSON.stringify({ user_id: userId })
        });
    }
}

// Initialize global API client
const api = new ApiClient();

// Real-time updates (could be enhanced with WebSockets)
class MessagePoller {
    constructor(userId, callback, interval = 5000) {
        this.userId = userId;
        this.callback = callback;
        this.interval = interval;
        this.polling = false;
        this.lastMessageId = null;
    }
    
    start() {
        if (this.polling) return;
        
        this.polling = true;
        this.poll();
    }
    
    stop() {
        this.polling = false;
    }
    
    async poll() {
        if (!this.polling) return;
        
        try {
            const messages = await api.getMessages(this.userId);
            
            if (messages.length > 0) {
                const latestMessage = messages[messages.length - 1];
                
                if (!this.lastMessageId || latestMessage.id > this.lastMessageId) {
                    this.callback(messages);
                    this.lastMessageId = latestMessage.id;
                }
            }
        } catch (error) {
            console.error('Polling error:', error);
        }
        
        setTimeout(() => this.poll(), this.interval);
    }
}

// Utility functions for UI
function showLoading(element, text = 'Loading...') {
    element.innerHTML = `
        <div class="text-center py-3">
            <div class="spinner-border spinner-border-sm text-primary" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
            <span class="ms-2">${text}</span>
        </div>
    `;
}

function showError(element, message) {
    element.innerHTML = `
        <div class="alert alert-danger">
            <i class="fas fa-exclamation-triangle me-2"></i>
            ${message}
        </div>
    `;
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString();
}

// Initialize tooltips and popovers
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize Bootstrap popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

// Export for use in other scripts
window.AudioChatTranslator = {
    AudioRecorder,
    ApiClient,
    MessagePoller,
    api,
    getCookie,
    showToast,
    formatFileSize,
    validateAudioFile,
    showLoading,
    showError,
    formatTime,
    formatDate
};
