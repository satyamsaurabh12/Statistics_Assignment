/**
 * Court Data Fetcher - Main JavaScript File
 * Contains utility functions and UI enhancements
 */

// Global configuration
const CONFIG = {
    API_TIMEOUT: 30000,
    CAPTCHA_REFRESH_INTERVAL: 300000, // 5 minutes
    MAX_RETRIES: 3
};

// Utility functions
const Utils = {
    /**
     * Show a toast notification
     */
    showToast: function(message, type = 'info') {
        const toastContainer = this.getOrCreateToastContainer();
        const toastId = 'toast_' + Date.now();
        
        const toastHtml = `
            <div id="${toastId}" class="toast align-items-center text-bg-${type} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        <i class="fas fa-${this.getIconForType(type)} me-2"></i>
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;
        
        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        const toastElement = document.getElementById(toastId);
        const toast = new bootstrap.Toast(toastElement, {
            autohide: true,
            delay: 5000
        });
        
        toast.show();
        
        // Remove toast element after it's hidden
        toastElement.addEventListener('hidden.bs.toast', function() {
            toastElement.remove();
        });
    },
    
    /**
     * Get or create toast container
     */
    getOrCreateToastContainer: function() {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1055';
            document.body.appendChild(container);
        }
        return container;
    },
    
    /**
     * Get icon for toast type
     */
    getIconForType: function(type) {
        const icons = {
            'success': 'check-circle',
            'danger': 'exclamation-triangle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle',
            'primary': 'info-circle'
        };
        return icons[type] || 'info-circle';
    },
    
    /**
     * Format date string
     */
    formatDate: function(dateString) {
        if (!dateString) return 'Not available';
        
        try {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-IN', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        } catch (e) {
            return dateString;
        }
    },
    
    /**
     * Debounce function
     */
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    /**
     * Show loading spinner
     */
    showLoading: function(element, text = 'Loading...') {
        if (typeof element === 'string') {
            element = document.getElementById(element);
        }
        
        if (element) {
            element.innerHTML = `
                <div class="d-flex align-items-center justify-content-center p-3">
                    <div class="spinner-border spinner-border-sm text-primary me-2" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <span class="text-muted">${text}</span>
                </div>
            `;
        }
    },
    
    /**
     * Hide loading and show error
     */
    showError: function(element, message = 'An error occurred') {
        if (typeof element === 'string') {
            element = document.getElementById(element);
        }
        
        if (element) {
            element.innerHTML = `
                <div class="alert alert-danger d-flex align-items-center" role="alert">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    <div>${message}</div>
                </div>
            `;
        }
    },
    
    /**
     * Validate form data
     */
    validateForm: function(formData, requiredFields) {
        const errors = [];
        
        requiredFields.forEach(field => {
            if (!formData[field] || formData[field].trim() === '') {
                errors.push(`${field.replace('_', ' ').toUpperCase()} is required`);
            }
        });
        
        return errors;
    },
    
    /**
     * Copy text to clipboard
     */
    copyToClipboard: function(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(() => {
                this.showToast('Copied to clipboard!', 'success');
            }).catch(() => {
                this.fallbackCopyToClipboard(text);
            });
        } else {
            this.fallbackCopyToClipboard(text);
        }
    },
    
    /**
     * Fallback copy to clipboard
     */
    fallbackCopyToClipboard: function(text) {
        const textArea = document.createElement('textarea');
        textArea.value = text;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        textArea.style.top = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        
        try {
            document.execCommand('copy');
            this.showToast('Copied to clipboard!', 'success');
        } catch (err) {
            this.showToast('Failed to copy to clipboard', 'danger');
        }
        
        document.body.removeChild(textArea);
    }
};

// API helper functions
const API = {
    /**
     * Make API request with error handling
     */
    request: function(url, options = {}) {
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
            timeout: CONFIG.API_TIMEOUT
        };
        
        const finalOptions = { ...defaultOptions, ...options };
        
        return fetch(url, finalOptions)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .catch(error => {
                console.error('API request failed:', error);
                Utils.showToast(`API Error: ${error.message}`, 'danger');
                throw error;
            });
    },
    
    /**
     * Get states with caching
     */
    getStates: function() {
        const cached = sessionStorage.getItem('states');
        if (cached) {
            return Promise.resolve(JSON.parse(cached));
        }
        
        return this.request('/api/states')
            .then(data => {
                sessionStorage.setItem('states', JSON.stringify(data));
                return data;
            });
    },
    
    /**
     * Get districts with caching
     */
    getDistricts: function(stateCode) {
        const cacheKey = `districts_${stateCode}`;
        const cached = sessionStorage.getItem(cacheKey);
        if (cached) {
            return Promise.resolve(JSON.parse(cached));
        }
        
        return this.request(`/api/districts/${stateCode}`)
            .then(data => {
                sessionStorage.setItem(cacheKey, JSON.stringify(data));
                return data;
            });
    }
};

// Form enhancement functions
const FormEnhancements = {
    /**
     * Initialize all form enhancements
     */
    init: function() {
        this.addFormValidation();
        this.addInputFormatting();
        this.addTooltips();
        this.addKeyboardShortcuts();
    },
    
    /**
     * Add real-time form validation
     */
    addFormValidation: function() {
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            form.addEventListener('submit', function(e) {
                if (!form.checkValidity()) {
                    e.preventDefault();
                    e.stopPropagation();
                    Utils.showToast('Please fill in all required fields', 'warning');
                }
                form.classList.add('was-validated');
            });
        });
    },
    
    /**
     * Add input formatting
     */
    addInputFormatting: function() {
        // Format case number input
        const caseNumberInput = document.getElementById('case_number');
        if (caseNumberInput) {
            caseNumberInput.addEventListener('input', function(e) {
                // Remove non-alphanumeric characters except slash and dash
                e.target.value = e.target.value.replace(/[^a-zA-Z0-9\-\/]/g, '');
            });
        }
        
        // Format CAPTCHA input
        const captchaInput = document.getElementById('captcha');
        if (captchaInput) {
            captchaInput.addEventListener('input', function(e) {
                // Convert to uppercase
                e.target.value = e.target.value.toUpperCase();
            });
        }
    },
    
    /**
     * Add tooltips to form elements
     */
    addTooltips: function() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function(tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    },
    
    /**
     * Add keyboard shortcuts
     */
    addKeyboardShortcuts: function() {
        document.addEventListener('keydown', function(e) {
            // Ctrl+Enter to submit form
            if (e.ctrlKey && e.key === 'Enter') {
                const submitBtn = document.querySelector('button[type="submit"]');
                if (submitBtn && !submitBtn.disabled) {
                    submitBtn.click();
                }
            }
            
            // F5 to refresh CAPTCHA
            if (e.key === 'F5' && document.getElementById('refresh-captcha')) {
                e.preventDefault();
                document.getElementById('refresh-captcha').click();
            }
        });
    }
};

// UI Enhancement functions
const UIEnhancements = {
    /**
     * Initialize all UI enhancements
     */
    init: function() {
        this.addAnimations();
        this.addProgressIndicators();
        this.addBackToTop();
        this.addSearchHighlighting();
    },
    
    /**
     * Add fade-in animations to cards
     */
    addAnimations: function() {
        const cards = document.querySelectorAll('.card');
        cards.forEach((card, index) => {
            card.style.animationDelay = `${index * 0.1}s`;
            card.classList.add('fade-in');
        });
    },
    
    /**
     * Add progress indicators for long operations
     */
    addProgressIndicators: function() {
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            form.addEventListener('submit', function() {
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    const originalText = submitBtn.innerHTML;
                    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
                    submitBtn.disabled = true;
                    
                    // Re-enable after timeout (fallback)
                    setTimeout(() => {
                        submitBtn.innerHTML = originalText;
                        submitBtn.disabled = false;
                    }, 30000);
                }
            });
        });
    },
    
    /**
     * Add back to top button
     */
    addBackToTop: function() {
        const backToTopBtn = document.createElement('button');
        backToTopBtn.innerHTML = '<i class="fas fa-chevron-up"></i>';
        backToTopBtn.className = 'btn btn-primary position-fixed';
        backToTopBtn.style.cssText = `
            bottom: 20px;
            right: 20px;
            z-index: 1000;
            border-radius: 50%;
            width: 50px;
            height: 50px;
            display: none;
            box-shadow: 0 2px 10px rgba(0,0,0,0.3);
        `;
        
        backToTopBtn.addEventListener('click', function() {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
        
        document.body.appendChild(backToTopBtn);
        
        window.addEventListener('scroll', function() {
            if (window.pageYOffset > 300) {
                backToTopBtn.style.display = 'block';
            } else {
                backToTopBtn.style.display = 'none';
            }
        });
    },
    
    /**
     * Add search result highlighting
     */
    addSearchHighlighting: function() {
        const searchParams = new URLSearchParams(window.location.search);
        const searchTerm = searchParams.get('case_number');
        
        if (searchTerm) {
            const textElements = document.querySelectorAll('p, td, span');
            textElements.forEach(element => {
                if (element.textContent.includes(searchTerm)) {
                    element.innerHTML = element.innerHTML.replace(
                        new RegExp(searchTerm, 'gi'),
                        `<mark class="bg-warning">${searchTerm}</mark>`
                    );
                }
            });
        }
    }
};

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    FormEnhancements.init();
    UIEnhancements.init();
    
    // Add global error handler
    window.addEventListener('error', function(e) {
        console.error('Global error:', e.error);
        Utils.showToast('An unexpected error occurred', 'danger');
    });
    
    // Add unhandled promise rejection handler
    window.addEventListener('unhandledrejection', function(e) {
        console.error('Unhandled promise rejection:', e.reason);
        Utils.showToast('A network error occurred', 'danger');
    });
    
    // Show welcome message for first-time users
    if (!localStorage.getItem('visited_before')) {
        setTimeout(() => {
            Utils.showToast('Welcome to Court Data Fetcher! Start by selecting your state and district.', 'info');
            localStorage.setItem('visited_before', 'true');
        }, 1000);
    }
});

// Export for global use
window.CourtDataFetcher = {
    Utils,
    API,
    FormEnhancements,
    UIEnhancements,
    CONFIG
};