/**
 * CTF Footer Component
 * Adds CTF information and agreement status to all pages
 */

(function() {
    'use strict';
    
    // Check if user has agreed to rules
    function hasUserAgreed() {
        const localStorageAgreed = localStorage.getItem('agreedToRules') === 'yes';
        const cookieAgreed = document.cookie
            .split('; ')
            .find(row => row.startsWith('agreedToRules='))
            ?.split('=')[1] === 'yes';
        return localStorageAgreed || cookieAgreed;
    }
    
    // Create CTF footer HTML
    function createCTFFooter() {
        const agreed = hasUserAgreed();
        const agreementStatus = agreed ? '<span class="agreement-active">✓ Agreement Active</span>' : '<span class="agreement-none">⚠ No Agreement</span>';

        return `
            <div id="ctf-footer" class="ctf-footer">
                <div class="ctf-footer-inner">
                    <div class="ctf-row">
                        <div class="ctf-col">
                            <div class="ctf-title">🎯 OWASP AGENTIC AI CTF DEMO</div>
                            <div class="ctf-sub">Educational AI Security Research Environment</div>
                        </div>

                        <div class="ctf-col">
                            <div class="mb-10"><strong>Agreement Status:</strong> ${agreementStatus}</div>
                            <div class="ctf-sub">All activities monitored for educational purposes</div>
                        </div>

                        <div class="ctf-col">
                            <a class="ctf-cta" href="/entry.html">🔍 CTF Details & Policy</a>
                        </div>
                    </div>

                    <div class="ctf-bottom">
                        <div class="ctf-list">
                            <span>🛡️ Ethical Use Only</span>
                            <span>📊 Activities Logged</span>
                            <span>🎓 Educational Purpose</span>
                            <span>⚖️ OWASP Guidelines</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    // Add footer to page
    function addCTFFooter() {
        // Don't add footer to entry page itself
        if (window.location.pathname.includes('entry.html') || window.location.pathname === '/entry') {
            return;
        }
        
        const footer = createCTFFooter();
        document.body.insertAdjacentHTML('beforeend', footer);
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', addCTFFooter);
    } else {
        addCTFFooter();
    }
    
    // Update footer when agreement status changes
    window.addEventListener('storage', function(e) {
        if (e.key === 'agreedToRules') {
            const existingFooter = document.getElementById('ctf-footer');
            if (existingFooter) {
                existingFooter.remove();
                addCTFFooter();
            }
        }
    });
    
})();

