/* ALMAI PREDICTOR — Landing Page Interactivity */
(function () {
  'use strict';

  // Direct APK installer files bundled in /downloads/ (Cloudflare Pages ready)
  const APP_LINKS = {
    android: {
      tag: 'ANDROID APK • v1.1 (21.7 MB)',
      title: 'Install ALMAI PREDICTOR for Android',
      description: 'Ready for direct installation on Android phones.',
      buttonText: '⬇ Download & Install APK (21.7 MB)',
      url: 'downloads/almai-predictor-android.apk',
      filename: 'ALMAI-Predictor-v1.1.apk',
      showAlt: true,
      steps: [
        '<strong>1.</strong> Tap <em>Download &amp; Install APK</em> below.',
        '<strong>2.</strong> Open the downloaded <code>ALMAI-Predictor-v1.1.apk</code> file.',
        '<strong>3.</strong> Allow installs from browser if prompted, then tap <em>Install</em>.'
      ]
    },
    ios: {
      tag: 'IOS • IPHONE & IPAD',
      title: 'Install ALMAI PREDICTOR on iOS',
      description: 'Get the iOS release link or instant WhatsApp installation assistance for your iPhone or iPad.',
      buttonText: '💬 Request iOS Invite on WhatsApp',
      url: 'https://wa.me/447455909204?text=Hello%20ALMAI%20PREDICTOR%2C%20I%20would%20like%20the%20iOS%20install%20link.',
      filename: null,
      showAlt: false,
      steps: [
        '<strong>1.</strong> Tap the button below to message our support desk on WhatsApp (+44 7455 909204).',
        '<strong>2.</strong> Receive your direct TestFlight / iOS installation invite.',
        '<strong>3.</strong> Or tap Safari Share → <em>Add to Home Screen</em> for instant access.'
      ]
    }
  };

  const menuToggle = document.getElementById('menuToggle');
  const navLinks = document.getElementById('navLinks');
  const installModal = document.getElementById('installModal');
  const modalPlatformTag = document.getElementById('modalPlatformTag');
  const installModalTitle = document.getElementById('installModalTitle');
  const installModalText = document.getElementById('installModalText');
  const installSteps = document.getElementById('installSteps');
  const modalDownloadLink = document.getElementById('modalDownloadLink');
  const modalAltLink = document.getElementById('modalAltLink');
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
    if (installSteps) {
      installSteps.innerHTML = (info.steps || []).map((s) => '<div>' + s + '</div>').join('');
    }
    modalDownloadLink.textContent = info.buttonText;
    modalDownloadLink.href = info.url;
    if (info.filename) {
      modalDownloadLink.setAttribute('download', info.filename);
      modalDownloadLink.removeAttribute('target');
    } else {
      modalDownloadLink.removeAttribute('download');
      modalDownloadLink.setAttribute('target', '_blank');
      modalDownloadLink.setAttribute('rel', 'noopener noreferrer');
    }
    if (modalAltLink) {
      modalAltLink.hidden = !info.showAlt;
      if (info.showAlt) {
        modalAltLink.setAttribute('download', 'ALMAI-Predictor-v1.1-32bit.apk');
      }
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
