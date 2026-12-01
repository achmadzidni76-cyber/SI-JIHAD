/**
 * SI JIHAD - Main JavaScript
 * Pondok Pesantren Al-Hikmah 2 Brebes
 */

document.addEventListener('DOMContentLoaded', function () {
  // 0. Global Chart.js Font Family (Poppins)
  if (typeof Chart !== 'undefined') {
    Chart.defaults.font.family = "'Poppins', sans-serif";
  }

  // 1. Initialize AOS (Animate On Scroll)
  if (typeof AOS !== 'undefined') {
    AOS.init({
      duration: 700,
      easing: 'ease-out-cubic',
      once: true,
      offset: 60
    });
  }

  // 2. Real-time Clock (WIB - Asia/Jakarta, responsive compact format on mobile)
  const clockElement = document.getElementById('liveClockWIB');
  if (clockElement) {
    function updateClock() {
      const now = new Date();
      const isMobile = window.innerWidth < 576;
      const options = isMobile
        ? {
            timeZone: 'Asia/Jakarta',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
          }
        : {
            timeZone: 'Asia/Jakarta',
            weekday: 'long',
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
          };
      clockElement.textContent = new Intl.DateTimeFormat('id-ID', options).format(now) + ' WIB';
    }
    updateClock();
    setInterval(updateClock, 1000);
    window.addEventListener('resize', updateClock, { passive: true });
  }

  // 3. Sidebar Toggle (Mobile Offcanvas + Desktop Collapse with Persistence)
  const sidebar = document.getElementById('dashboardSidebar');
  const sidebarToggleMobile = document.getElementById('sidebarToggle');
  const sidebarCloseMobile = document.getElementById('sidebarCloseMobile');
  const sidebarToggleDesktop = document.getElementById('sidebarCollapseDesktop');
  const sidebarOverlay = document.getElementById('sidebarOverlay');

  function closeMobileSidebar() {
    if (sidebar) sidebar.classList.remove('show');
    if (sidebarOverlay) sidebarOverlay.classList.add('d-none');
    document.body.classList.remove('sidebar-mobile-open');
  }

  function openMobileSidebar() {
    if (sidebar) sidebar.classList.add('show');
    if (sidebarOverlay) sidebarOverlay.classList.remove('d-none');
    document.body.classList.add('sidebar-mobile-open');
  }

  // Restore desktop collapsed preference
  if (window.innerWidth >= 992 && localStorage.getItem('sijihad_sidebar_collapsed') === '1') {
    document.body.classList.add('sidebar-collapsed');
  }

  if (sidebarToggleDesktop) {
    sidebarToggleDesktop.addEventListener('click', function () {
      document.body.classList.toggle('sidebar-collapsed');
      const isCollapsed = document.body.classList.contains('sidebar-collapsed');
      localStorage.setItem('sijihad_sidebar_collapsed', isCollapsed ? '1' : '0');
    });
  }

  if (sidebarToggleMobile && sidebar) {
    sidebarToggleMobile.addEventListener('click', function () {
      if (sidebar.classList.contains('show')) {
        closeMobileSidebar();
      } else {
        openMobileSidebar();
      }
    });
  }

  if (sidebarCloseMobile) {
    sidebarCloseMobile.addEventListener('click', closeMobileSidebar);
  }

  if (sidebarOverlay) {
    sidebarOverlay.addEventListener('click', closeMobileSidebar);
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && sidebar && sidebar.classList.contains('show')) {
      closeMobileSidebar();
    }
  });

  window.addEventListener('resize', function () {
    if (window.innerWidth >= 992 && sidebar && sidebar.classList.contains('show')) {
      closeMobileSidebar();
    }
  }, { passive: true });

  // Floating navbar scrolled elevation
  const floatingNavbar = document.querySelector('.navbar-landing');
  if (floatingNavbar) {
    const syncNavbarScroll = () => {
      floatingNavbar.classList.toggle('scrolled', window.scrollY > 24);
    };
    syncNavbarScroll();
    window.addEventListener('scroll', syncNavbarScroll, { passive: true });
  }

  // 4. Initialize Tooltips
  if (typeof bootstrap !== 'undefined') {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
      return new bootstrap.Tooltip(tooltipTriggerEl);
    });
  }

  // 5. Password toggle visibility
  const togglePasswordBtns = document.querySelectorAll('.btn-toggle-password');
  togglePasswordBtns.forEach(btn => {
    btn.addEventListener('click', function () {
      const targetId = this.getAttribute('data-target');
      const input = document.getElementById(targetId);
      const icon = this.querySelector('i');
      if (input) {
        if (input.type === 'password') {
          input.type = 'text';
          if (icon) {
            icon.classList.remove('bi-eye');
            icon.classList.add('bi-eye-slash');
          }
        } else {
          input.type = 'password';
          if (icon) {
            icon.classList.remove('bi-eye-slash');
            icon.classList.add('bi-eye');
          }
        }
      }
    });
  });

  // 6. Auto-hide alert messages after 5 seconds
  const autoDismissAlerts = document.querySelectorAll('.alert-dismissible');
  autoDismissAlerts.forEach(alert => {
    setTimeout(() => {
      try {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
      } catch (e) {}
    }, 5000);
  });

  // 7. Landing Page Dynamic Active Navigation (Click & ScrollSpy)
  const landingNavLinks = document.querySelectorAll('#landingNavbarNav .nav-link[href^="#"]');
  if (landingNavLinks.length > 0) {
    const sections = [];
    landingNavLinks.forEach(link => {
      const targetId = link.getAttribute('href').substring(1);
      const section = document.getElementById(targetId);
      if (section) {
        sections.push({ id: targetId, element: section, link: link });
      }

      link.addEventListener('click', function () {
        landingNavLinks.forEach(l => l.classList.remove('active'));
        this.classList.add('active');

        // Auto close mobile navbar collapse if open
        const navbarCollapse = document.getElementById('navbarMain');
        if (navbarCollapse && navbarCollapse.classList.contains('show')) {
          const bsCollapse = bootstrap.Collapse.getInstance(navbarCollapse);
          if (bsCollapse) {
            bsCollapse.hide();
          } else {
            navbarCollapse.classList.remove('show');
          }
        }
      });
    });

    let isClickScrolling = false;
    landingNavLinks.forEach(link => {
      link.addEventListener('click', () => {
        isClickScrolling = true;
        setTimeout(() => { isClickScrolling = false; }, 800);
      });
    });

    function updateActiveNavOnScroll() {
      if (isClickScrolling) return;
      const scrollPos = window.scrollY + 140;

      // When near top
      if (window.scrollY < 120) {
        landingNavLinks.forEach(l => l.classList.remove('active'));
        const homeLink = document.querySelector('#landingNavbarNav .nav-link[href="#beranda"]');
        if (homeLink) homeLink.classList.add('active');
        return;
      }

      // When near bottom of page (reach footer #kontak)
      if ((window.innerHeight + window.scrollY) >= (document.documentElement.scrollHeight - 90)) {
        landingNavLinks.forEach(l => l.classList.remove('active'));
        const lastLink = landingNavLinks[landingNavLinks.length - 1];
        if (lastLink) lastLink.classList.add('active');
        return;
      }

      let activeSection = null;
      for (let i = 0; i < sections.length; i++) {
        const sec = sections[i];
        const top = sec.element.offsetTop;
        const height = sec.element.offsetHeight;
        if (scrollPos >= top && scrollPos < top + height) {
          activeSection = sec;
          break;
        }
      }

      if (activeSection) {
        landingNavLinks.forEach(l => l.classList.remove('active'));
        activeSection.link.classList.add('active');
      }
    }

    window.addEventListener('scroll', updateActiveNavOnScroll, { passive: true });
    updateActiveNavOnScroll();
  }
});
