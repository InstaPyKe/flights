/* ALMAI PREDICTOR — Landing Page Interactivity */
(function () {
  'use strict';

  // Configure your direct Android APK and iOS App Store / TestFlight links here
  const APP_LINKS = {
    android: {
      tag: 'ANDROID APP • v1.0',
      title: 'Install ALMAI PREDICTOR for Android',
      description: 'Download the official ALMAI PREDICTOR Android APK built in collaboration with Betika Gamblers.',
      url: '/downloads/almai-predictor-android.apk'
    },
    ios: {
      tag: 'IOS APP • v1.0',
      title: 'Install ALMAI PREDICTOR for iOS',
      description: 'Install ALMAI PREDICTOR on iPhone and iPad via our official iOS release.',
      url: 'https://testflight.apple.com/'
    }
  };

  const menuToggle = document.getElementById('menuToggle');
  const navLinks = document.getElementById('navLinks');
  const installModal = document.getElementById('installModal');
  const modalPlatformTag = document.getElementById('modalPlatformTag');
  const installModalTitle = document.getElementById('installModalTitle');
  const installModalText = document.getElementById('installModalText');
  const modalDownloadLink = document.getElementById('modalDownloadLink');
  const closeModalBtn = document.getElementById('closeModalBtn');
  const modalDismissBtn = document.getElementById('modalDismissBtn');
  const toast = document.getElementById('toast');
  const yearNow = document.getElementById('yearNow');

  if (yearNow) {
    yearNow.textContent = String(new Date().getFullYear());
  }

  // Toast helper
  let toastTimer = null;
  function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.hidden = true;
    }, 2600);
  }

  // Mobile menu toggle
  if (menuToggle && navLinks) {
    menuToggle.addEventListener('click', () => {
      const isOpen = navLinks.classList.toggle('open');
      menuToggle.setAttribute('aria-expanded', String(isOpen));
    });

    navLinks.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        navLinks.classList.remove('open');
        menuToggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // Install modal open/close
  function openInstallModal(platform) {
    const info = APP_LINKS[platform];
    if (!info || !installModal) return;

    modalPlatformTag.textContent = info.tag;
    installModalTitle.textContent = info.title;
    installModalText.textContent = info.description;
    modalDownloadLink.href = info.url;
    if (platform === 'android') {
      modalDownloadLink.setAttribute('download', '');
      modalDownloadLink.removeAttribute('target');
    } else {
      modalDownloadLink.removeAttribute('download');
      modalDownloadLink.setAttribute('target', '_blank');
      modalDownloadLink.setAttribute('rel', 'noopener noreferrer');
    }
    installModal.hidden = false;
  }

  function closeInstallModal() {
    if (installModal) installModal.hidden = true;
  }

  document.querySelectorAll('[data-install]').forEach((btn) => {
    btn.addEventListener('click', () => {
      openInstallModal(btn.getAttribute('data-install'));
    });
  });

  if (closeModalBtn) closeModalBtn.addEventListener('click', closeInstallModal);
  if (modalDismissBtn) modalDismissBtn.addEventListener('click', closeInstallModal);
  if (installModal) {
    installModal.addEventListener('click', (e) => {
      if (e.target === installModal) closeInstallModal();
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeInstallModal();
  });

  // One-click copy contact details
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const value = btn.getAttribute('data-copy');
      if (!value) return;
      if (navigator.clipboard) {
        navigator.clipboard.writeText(value).then(() => {
          showToast('Copied: ' + value);
        });
      } else {
        showToast(value);
      }
    });
  });

  // Smooth scroll reveal & active navbar tracking
  const revealNodes = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('visible');
          }
        });
      },
      { threshold: 0.12 }
    );
    revealNodes.forEach((node) => observer.observe(node));
  } else {
    revealNodes.forEach((node) => node.classList.add('visible'));
  }

  // Highlight active nav item on scroll
  const sections = ['welcome', 'about', 'install', 'contact']
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  window.addEventListener('scroll', () => {
    const scrollPos = window.scrollY + 140;
    let currentId = 'welcome';
    sections.forEach((sec) => {
      if (sec.offsetTop <= scrollPos) currentId = sec.id;
    });
    document.querySelectorAll('.nav-link').forEach((link) => {
      link.classList.toggle('active', link.getAttribute('href') === '#' + currentId);
    });
  }, { passive: true });
})();
