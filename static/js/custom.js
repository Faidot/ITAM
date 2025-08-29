// Custom JS for ITAM app. Moved from base.html

document.addEventListener('DOMContentLoaded', function() {
  const sidebar = document.getElementById('sidebar');
  const toggleBtn = document.getElementById('sidebarToggle');
  const mainContent = document.getElementById('main-content');
  // Restore sidebar state from localStorage
  if (sidebar && mainContent) {
    if (localStorage.getItem('sidebarCollapsed') === 'true') {
      sidebar.classList.add('sidebar-collapsed');
      mainContent.classList.add('sidebar-collapsed');
    } else {
      sidebar.classList.remove('sidebar-collapsed');
      mainContent.classList.remove('sidebar-collapsed');
    }
  }
  // Function to evenly space icons in collapsed sidebar using flexbox
  function fixSidebarFlex() {
    const nav = sidebar.querySelector('.nav');
    if (sidebar.classList.contains('sidebar-collapsed')) {
      nav.style.justifyContent = 'space-between';
      nav.style.height = '100%';
    } else {
      nav.style.justifyContent = '';
      nav.style.height = '';
    }
  }
  // Initial fix
  setTimeout(fixSidebarFlex, 100);
  // Fix on toggle
  // Ensure sidebar-text is hidden in collapsed mode
  function updateSidebarTextVisibility() {
    const sidebarTexts = sidebar.querySelectorAll('.sidebar-text');
    if (sidebar.classList.contains('sidebar-collapsed')) {
      sidebarTexts.forEach(el => el.style.display = 'none');
    } else {
      sidebarTexts.forEach(el => el.style.display = '');
    }
  }
  // Call on load and on toggle
  updateSidebarTextVisibility();
  if (sidebar && toggleBtn && mainContent) {
    toggleBtn.addEventListener('click', function() {
      sidebar.classList.toggle('sidebar-collapsed');
      mainContent.classList.toggle('sidebar-collapsed');
      // Save state to localStorage
      localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('sidebar-collapsed'));
      setTimeout(fixSidebarFlex, 300);
      updateSidebarTextVisibility();
    });
  }
  // Fix on window resize
  window.addEventListener('resize', function() {
    setTimeout(fixSidebarFlex, 100);
  });

  /* Bootstrap collapse handles group toggles now; adminGroup JS removed */

  // Live update header avatar after profile image upload
  window.updateHeaderAvatar = function(newImgUrl) {
    var headerImg = document.getElementById('headerProfileImg');
    if (headerImg && newImgUrl) {
      headerImg.src = newImgUrl + '?t=' + new Date().getTime(); // bust cache
    }
  }

  // Dark mode toggle logic
  const darkModeToggle = document.getElementById('darkModeToggle');
  const darkModeIcon = document.getElementById('darkModeIcon');
  function setDarkMode(enabled) {
    if (enabled) {
      document.body.classList.add('dark-mode');
      darkModeIcon.classList.remove('bi-moon');
      darkModeIcon.classList.add('bi-sun');
    } else {
      document.body.classList.remove('dark-mode');
      darkModeIcon.classList.remove('bi-sun');
      darkModeIcon.classList.add('bi-moon');
    }
    localStorage.setItem('darkMode', enabled ? 'true' : 'false');
  }
  // On load, set dark mode from localStorage
  if (localStorage.getItem('darkMode') === 'true') {
    setDarkMode(true);
  } else {
    setDarkMode(false);
  }
  if (darkModeToggle) {
    darkModeToggle.addEventListener('click', function() {
      setDarkMode(!document.body.classList.contains('dark-mode'));
    });
  }

  // Notification badge and dot show/hide logic
  var notificationBadge = document.getElementById('notificationBadge');
  var notificationDropdown = document.getElementById('notificationDropdown');
  var notificationMenu = notificationDropdown ? notificationDropdown.nextElementSibling : null;
  var notificationsExist = false;
  if (notificationMenu) {
    var items = notificationMenu.querySelectorAll('.dropdown-item-text');
    if (items.length > 0 && items[0].textContent.trim() !== 'No notifications') {
      notificationsExist = true;
    }
  }
  if (notificationBadge) {
    notificationBadge.style.display = notificationsExist ? 'inline-block' : 'none';
  }
  // Add notification dot and badge to bell icon if notifications exist
  var dropdownLink = document.getElementById('notificationDropdown');
  var bellIcon = dropdownLink ? dropdownLink.querySelector('.bi-bell') : null;
  if (dropdownLink && bellIcon) {
    var existingDot = bellIcon.parentElement.querySelector('.notification-dot');
    if (notificationsExist) {
      if (!existingDot) {
        var dot = document.createElement('span');
        dot.className = 'notification-dot';
        bellIcon.parentElement.appendChild(dot);
      }
    } else {
      if (existingDot) {
        existingDot.remove();
      }
    }
    // Remove dot and badge when dropdown is opened
    dropdownLink.addEventListener('show.bs.dropdown', function() {
      var dot = bellIcon.parentElement.querySelector('.notification-dot');
      if (dot) dot.remove();
      var badge = document.getElementById('notificationBadge');
      if (badge) badge.style.display = 'none';
    });
  }
});
