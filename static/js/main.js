// Main JS for Cognitive Management System
document.addEventListener('DOMContentLoaded', () => {
    console.log('Cognitive Management System Loaded');

    // Smooth scroll for anchors
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            if (this.hasAttribute('hx-get')) return; // Let HTMX handle it if it's an HTMX link
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });

    // Theme Toggle Logic
    const themeToggle = document.getElementById('themeToggle');
    const body = document.body;
    const icon = themeToggle ? themeToggle.querySelector('i') : null;

    // Check for saved theme
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        body.classList.add('dark-theme');
        if (icon) icon.className = 'fas fa-sun';
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            body.classList.toggle('dark-theme');
            const isDark = body.classList.contains('dark-theme');
            localStorage.setItem('theme', isDark ? 'dark' : 'light');

            if (icon) {
                icon.className = isDark ? 'fas fa-sun' : 'fas fa-moon';
            }
        });
    }

    // Global Search Logic
    const searchInput = document.getElementById('globalSearch');
    const searchResults = document.getElementById('searchResults');

    if (searchInput && searchResults) {
        let debounceTimer;
        searchInput.addEventListener('input', (e) => {
            const query = e.target.value.trim();
            clearTimeout(debounceTimer);
            if (query.length < 2) {
                searchResults.style.display = 'none';
                return;
            }

            debounceTimer = setTimeout(() => {
                fetch(`/api/search?q=${encodeURIComponent(query)}`)
                    .then(r => r.json())
                    .then(data => {
                        if (data.length > 0) {
                            searchResults.innerHTML = data.map(item => `
                                <a href="/${item.type.toLowerCase()}s?view=${item.id}" 
                                   class="search-result-item"
                                   hx-get="/${item.type.toLowerCase()}s?view=${item.id}"
                                   hx-target="#main-content-area"
                                   hx-push-url="true">
                                    <div class="result-type">${item.type}</div>
                                    <div class="result-text">${item.text}</div>
                                </a>
                            `).join('');
                            // Process new HTMX elements
                            if (window.htmx) htmx.process(searchResults);
                            searchResults.style.display = 'block';
                        } else {
                            searchResults.innerHTML = '<div class="search-result-item">No results found</div>';
                            searchResults.style.display = 'block';
                        }
                    });
            }, 300);
        });

        document.addEventListener('click', (e) => {
            if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
                searchResults.style.display = 'none';
            }
        });
    }

    // Notification System Logic
    const notificationBtn = document.getElementById('notificationBtn');
    const notificationDropdown = document.getElementById('notificationDropdown');
    const notificationBadge = document.getElementById('notificationBadge');
    const notificationList = document.getElementById('notificationList');
    const markAllReadBtn = document.getElementById('markAllRead');

    const mockNotifications = [
        {
            id: 1,
            title: 'System Update',
            desc: 'Database optimization completed successfully.',
            time: '2 mins ago',
            type: 'system',
            unread: true
        },
        {
            id: 2,
            title: 'New Work Order',
            desc: 'A new maintenance task has been assigned to you.',
            time: '1 hour ago',
            type: 'task',
            unread: true
        },
        {
            id: 3,
            title: 'Security Alert',
            desc: 'New login detected from an unrecognized device.',
            time: '3 hours ago',
            type: 'security',
            unread: true
        }
    ];

    function renderNotifications() {
        if (!notificationList) return;

        const unreadCount = mockNotifications.filter(n => n.unread).length;
        if (notificationBadge) {
            notificationBadge.textContent = unreadCount;
            notificationBadge.style.display = unreadCount > 0 ? 'flex' : 'none';
        }

        notificationList.innerHTML = mockNotifications.map(n => `
            <div class="notification-item ${n.unread ? 'unread' : ''}" 
                 onclick="window.markNotiRead(${n.id})"
                 style="cursor: pointer;">
                <div class="noti-icon" style="background: ${getNotiColor(n.type)}">
                    <i class="fas ${getNotiIcon(n.type)}" style="color: white"></i>
                </div>
                <div class="noti-info">
                    <div class="noti-title">${n.title}</div>
                    <div class="noti-desc">${n.desc}</div>
                    <div class="noti-time">${n.time}</div>
                </div>
            </div>
        `).join('');
    }

    function getNotiIcon(type) {
        switch (type) {
            case 'security': return 'fa-shield-alt';
            case 'task': return 'fa-tasks';
            default: return 'fa-info-circle';
        }
    }

    function getNotiColor(type) {
        switch (type) {
            case 'security': return '#ef4444';
            case 'task': return '#3b82f6';
            default: return '#10b981';
        }
    }

    window.markNotiRead = (id) => {
        const noti = mockNotifications.find(n => n.id === id);
        if (noti && noti.unread) {
            noti.unread = false;
            renderNotifications();
            showToast('Notification marked as read', 'success');
        }
    };

    if (notificationBtn && notificationDropdown) {
        notificationBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            notificationDropdown.classList.toggle('active');

            // Close search if open
            if (searchResults) searchResults.style.display = 'none';
        });

        document.addEventListener('click', (e) => {
            if (!notificationDropdown.contains(e.target) && !notificationBtn.contains(e.target)) {
                notificationDropdown.classList.remove('active');
            }
        });
    }

    if (markAllReadBtn) {
        markAllReadBtn.addEventListener('click', () => {
            mockNotifications.forEach(n => n.unread = false);
            renderNotifications();
            showToast('All notifications marked as read', 'success');
        });
    }

    // Help Button Logic
    const helpBtn = document.getElementById('helpBtn');
    const helpModal = document.getElementById('helpModal');
    const closeHelp = document.getElementById('closeHelp');

    if (helpBtn && helpModal) {
        helpBtn.addEventListener('click', () => {
            helpModal.classList.add('active');
        });
    }

    if (closeHelp && helpModal) {
        closeHelp.addEventListener('click', () => {
            helpModal.classList.remove('active');
        });
    }

    // Support Resources Interactivity
    const supportHubBtn = document.getElementById('supportHubBtn');
    const emailUsBtn = document.getElementById('emailUsBtn');

    if (supportHubBtn) {
        supportHubBtn.addEventListener('click', (e) => {
            e.preventDefault();
            showToast('Connecting to Support Hub... Please wait.', 'info');
            setTimeout(() => {
                showToast('Support Hub is currently undergoing maintenance. Please try again later or Email Us.', 'warning');
            }, 1000);
        });
    }

    if (emailUsBtn) {
        emailUsBtn.addEventListener('click', () => {
            showToast('Opening your email client...', 'success');
        });
    }

    // Close on outside click
    window.addEventListener('click', (e) => {
        if (e.target === helpModal) {
            helpModal.classList.remove('active');
        }
    });

    // Profile Save
    const saveProfileBtn = document.getElementById('saveProfileBtn');
    if (saveProfileBtn) {
        saveProfileBtn.addEventListener('click', () => {
            const formData = new FormData(document.getElementById('profileForm'));
            fetch('/api/settings/profile', {
                method: 'POST',
                body: formData
            })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showToast(data.message, 'success');
                        setTimeout(() => location.reload(), 1000);
                    } else {
                        showToast(data.error, 'error');
                    }
                });
        });
    }

    // Password Update
    const passwordForm = document.getElementById('passwordForm');
    if (passwordForm) {
        passwordForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const formData = new FormData(passwordForm);
            fetch('/api/settings/password', {
                method: 'POST',
                body: formData
            })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showToast(data.message, 'success');
                        passwordForm.reset();
                    } else {
                        showToast(data.error, 'error');
                    }
                });
        });
    }

    // Notification Save
    const saveNotiBtn = document.getElementById('saveNotiBtn');
    if (saveNotiBtn) {
        saveNotiBtn.addEventListener('click', () => {
            const formData = new FormData(document.getElementById('notiForm'));
            fetch('/api/settings/notifications', {
                method: 'POST',
                body: formData
            })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showToast(data.message, 'success');
                    }
                });
        });
    }

    // Appearance (Theme Selection)
    const themeOptions = document.querySelectorAll('.theme-option');
    themeOptions.forEach(opt => {
        opt.addEventListener('click', () => {
            const theme = opt.dataset.theme;

            // Remove active from others
            themeOptions.forEach(o => o.classList.remove('active'));
            opt.classList.add('active');

            // Save to backend
            const formData = new FormData();
            formData.append('theme', theme);
            fetch('/api/settings/appearance', {
                method: 'POST',
                body: formData
            })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showToast(`Theme updated to ${theme}`, 'success');
                        // Apply immediate if possible (already handled by layout toggle logic mostly)
                        if (theme === 'dark') {
                            document.body.classList.add('dark-theme');
                        } else if (theme === 'light') {
                            document.body.classList.remove('dark-theme');
                        }
                        localStorage.setItem('theme', theme);
                    }
                });
        });
    });

    // 2FA Setup Mock
    const setup2faBtn = document.getElementById('setup2faBtn');
    if (setup2faBtn) {
        setup2faBtn.addEventListener('click', () => {
            showToast('Initializing Secure 2FA Environment...', 'info');
            setTimeout(() => {
                showToast('2FA setup is currently invitation-only for Admin users.', 'warning');
            }, 1200);
        });
    }

    // Settings Navigation Active State
    const settingsNavItems = document.querySelectorAll('.settings-nav-item');
    settingsNavItems.forEach(item => {
        item.addEventListener('click', () => {
            settingsNavItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');
        });
    });

    // System Stats Fetcher
    function fetchSystemStats() {
        const dbStatus = document.getElementById('dbStatus');
        const dbMeta = document.getElementById('dbMeta');
        const sysHealth = document.getElementById('sysHealth');
        const sysMeta = document.getElementById('sysMeta');
        const apiStatus = document.getElementById('apiStatus');
        const apiMeta = document.getElementById('apiMeta');

        if (!dbStatus) return; // Not on settings page

        fetch('/api/system/stats')
            .then(r => r.json())
            .then(data => {
                if (data.error) {
                    showToast('Failed to fetch system stats', 'error');
                    return;
                }

                // Database
                dbStatus.textContent = data.database.status;
                dbMeta.textContent = `Users: ${data.database.users}, Contracts: ${data.database.contracts}`;

                // System
                sysHealth.textContent = 'Active';
                sysMeta.textContent = `CPU: ${data.system.cpu}, RAM: ${data.system.memory}`;

                // API
                apiStatus.textContent = data.api.gemini;
                apiMeta.textContent = `Latency: ${data.api.latency}`;
            })
            .catch(err => {
                console.error('Stats error:', err);
            });
    }

    const refreshStatsBtn = document.getElementById('refreshStatsBtn');
    if (refreshStatsBtn) {
        refreshStatsBtn.addEventListener('click', () => {
            showToast('Refreshing system diagnostics...', 'info');
            fetchSystemStats();
        });
        // Initial fetch
        fetchSystemStats();
    }

    // Initial render
    renderNotifications();
});

// HTMX Global Handlers for SPA Feel
document.body.addEventListener('htmx:beforeRequest', () => {
    document.body.style.cursor = 'wait';
});

document.body.addEventListener('htmx:afterOnLoad', () => {
    document.body.style.cursor = 'default';
});

document.body.addEventListener('htmx:afterSwap', function (evt) {
    // 1. Update Sidebar Active state
    const currentPath = window.location.pathname;
    document.querySelectorAll('.nav-link').forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // 2. Re-trigger any Lucide icons
    if (window.lucide) {
        window.lucide.createIcons();
    }

    // 3. Manually trigger DOMContentLoaded-like events for replaced scripts
    // This is a bit of a hack but ensures existing scripts run
    document.dispatchEvent(new Event('DOMContentLoaded'));

    console.log('HTMX Swap Complete:', currentPath);
});

/**
 * Show a professional toast notification
 */
function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    let icon = 'fa-check-circle';
    if (type === 'error') icon = 'fa-exclamation-circle';
    if (type === 'warning') icon = 'fa-exclamation-triangle';

    toast.innerHTML = `
        <i class="fas ${icon}"></i>
        <span>${message}</span>
    `;

    container.appendChild(toast);

    // Auto-remove
    setTimeout(() => {
        toast.classList.add('toast-fade-out');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// Export for global use
window.showToast = showToast;
