/* ALMAI SOCCER-SPOT — Minimalist Portal Interactivity */
(function () {
  'use strict';

  const STEP_CHECK_SVG =
    '<svg class="install-step-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="20 6 9 17 4 12" />' +
    '</svg>';

  const APP_LINKS = {
    android: {
      tag: 'ANDROID APK v1.5.8 (21.4 MB)',
      title: 'INSTALL ALMAI SOCCER-SPOT v1.5.8',
      description: '',
      buttonText: 'DOWNLOAD & INSTALL APK (21.4 MB)',
      url: 'downloads/almai-predictor-android.apk',
      filename: 'ALMAI-Soccer-Spot-v1.5.8.apk',
      showAlt: true,
      steps: [
        '<strong>1.</strong> Tap <em>Download &amp; Install APK</em> below.',
        '<strong>2.</strong> Open the downloaded <code>ALMAI-Soccer-Spot-v1.5.8.apk</code> file.',
        '<strong>3.</strong> Allow installs from browser if prompted, then tap <em>Install</em>.'
      ]
    },
    ios: {
      tag: 'IOS — IPHONE & IPAD',
      title: 'INSTALL ALMAI SOCCER-SPOT ON IOS',
      description: '',
      buttonText: 'REQUEST IOS INVITE ON WHATSAPP',
      url: 'https://wa.me/447455909204?text=Hello%20ALMAI%20SOCCER-SPOT%2C%20I%20would%20like%20the%20iOS%20install%20link.',
      filename: null,
      showAlt: false,
      steps: [
        '<strong>1.</strong> Tap the button below to message our live support desk on WhatsApp.',
        '<strong>2.</strong> Receive your iOS installation link.',
        '<strong>3.</strong> Or tap Safari Share, then <em>Add to Home Screen</em> for quick access.'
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
    if (installModalText) {
      const desc = (info.description || '').trim();
      installModalText.textContent = desc;
      installModalText.hidden = desc.length === 0;
    }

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
        modalAltLink.setAttribute('download', 'ALMAI-Soccer-Spot-v1.5.8-32bit.apk');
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

  // Staggered Scroll-Reveal Animations for Page Sections & Cards
  function initSectionAnimations() {
    const prefersReduced =
      window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) return;

    document.documentElement.classList.add('anim-ready');

    const revealGroups = [
      { selector: '#about .section-tag, #about .section-heading, #about .section-lead', cls: 'reveal', step: 70 },
      { selector: '#about .about-story-card', cls: 'reveal-scale', step: 0 },
      { selector: '#about .metric-tile', cls: 'reveal', step: 80 },
      { selector: '#about .pillar-card', cls: 'reveal', step: 100 },
      { selector: '#install .install-banner', cls: 'reveal-scale', step: 0 },
      { selector: '#contact .section-tag, #contact .section-heading, #contact .section-lead', cls: 'reveal', step: 70 },
      { selector: '#contact .contact-card', cls: 'reveal', step: 110 },
      { selector: '.footer-inner', cls: 'reveal', step: 0 }
    ];

    const targets = [];
    revealGroups.forEach((group) => {
      document.querySelectorAll(group.selector).forEach((el, idx) => {
        el.classList.add(group.cls);
        if (group.step > 0) {
          el.style.setProperty('--reveal-delay', idx * group.step + 'ms');
        }
        targets.push(el);
      });
    });

    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible');
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }
      );
      targets.forEach((el) => observer.observe(el));
    } else {
      targets.forEach((el) => el.classList.add('is-visible'));
    }
  }

  initSectionAnimations();
})();
