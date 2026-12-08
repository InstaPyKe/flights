/* ALMAIZA PREDICTOR — Minimalist Portal Interactivity */
(function () {
  'use strict';

  const STEP_CHECK_SVG =
    '<svg class="install-step-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="20 6 9 17 4 12" />' +
    '</svg>';

  // Direct APK installer files bundled in /downloads/ (Cloudflare Pages ready)
  const APP_LINKS = {
    android: {
      tag: 'ANDROID APK v1.5.1 (22.0 MB)',
      title: 'INSTALL ALMAIZA PREDICTOR v1.5.1',
      description:
        'Updated with start-page obsidian Sign In & Sign Up UI, 3-column Soccer AI cards, animated Soccer AI header & circular loader, flat STK/Withdraw/Session-Expired popups, and persistent Firebase sessions.',
      buttonText: 'DOWNLOAD & INSTALL APK (22.0 MB)',
      url: 'downloads/almai-predictor-android.apk',
      filename: 'ALMAI-Predictor-v1.5.1.apk',
      showAlt: true,
      steps: [
        '<strong>1.</strong> Tap <em>Download &amp; Install APK</em> below.',
        '<strong>2.</strong> Open the downloaded <code>ALMAI-Predictor-v1.5.1.apk</code> file.',
        '<strong>3.</strong> Allow installs from browser if prompted, then tap <em>Install</em>.'
      ]
    },
    ios: {
      tag: 'IOS — IPHONE & IPAD',
      title: 'INSTALL ALMAIZA PREDICTOR ON IOS',
      description:
        'Get the iOS release invite or instant WhatsApp installation assistance for your iPhone or iPad.',
      buttonText: 'REQUEST IOS INVITE ON WHATSAPP',
      url: 'https://wa.me/447455909204?text=Hello%20ALMAIZA%20PREDICTOR%2C%20I%20would%20like%20the%20iOS%20install%20link.',
      filename: null,
      showAlt: false,
      steps: [
        '<strong>1.</strong> Tap the button below to message our live support desk on WhatsApp.',
        '<strong>2.</strong> Receive your direct TestFlight / iOS installation invite.',
        '<strong>3.</strong> Or tap Safari Share, then <em>Add to Home Screen</em> for instant access.'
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
  const modalDownloadText = document.getElementById('modalDownloadText');
  const modalAltLink = document.getElementById('modalAltLink');
  const closeModalBtn = document.getElementById('closeModalBtn');
  const modalDismissBtn = document.getElementById('modalDismissBtn');
  const yearNow = document.getElementById('yearNow');
  const scrollProgress = document.getElementById('scrollProgress');

  if (yearNow) {
    yearNow.textContent = String(new Date().getFullYear());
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
      installSteps.innerHTML = (info.steps || [])
        .map((s) => '<div class="install-step-row">' + STEP_CHECK_SVG + '<span>' + s + '</span></div>')
        .join('');
    }

    if (modalDownloadText) {
      modalDownloadText.textContent = info.buttonText;
    } else {
      modalDownloadLink.textContent = info.buttonText;
    }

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
        modalAltLink.setAttribute('download', 'ALMAI-Predictor-v1.5.1-32bit.apk');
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

  // Highlight active nav item and update flat top scroll progress bar
  const sections = ['welcome', 'about', 'install', 'contact']
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  window.addEventListener(
    'scroll',
    () => {
      const scrollPos = window.scrollY + 140;
      let currentId = 'welcome';
      sections.forEach((sec) => {
        if (sec.offsetTop <= scrollPos) currentId = sec.id;
      });
      document.querySelectorAll('.nav-link').forEach((link) => {
        link.classList.toggle('active', link.getAttribute('href') === '#' + currentId);
      });

      if (scrollProgress) {
        const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const pct = Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100));
        scrollProgress.style.width = pct.toFixed(2) + '%';
      }
    },
    { passive: true }
  );
})();
