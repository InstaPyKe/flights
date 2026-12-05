/* ALMAI PREDICTOR — Dynamic Animations & Portal Interactivity */
(function () {
  'use strict';

  // Direct APK installer files bundled in /downloads/ (Cloudflare Pages ready)
  const APP_LINKS = {
    android: {
      tag: 'ANDROID APK • v1.5 (22.2 MB)',
      title: 'Install ALMAI PREDICTOR v1.5 for Android',
      description: 'Updated with online-only Firebase Auth, borderless Live Flight view, in-app Referral Rewards with Hooray celebration popup, start-page country picker, and bold branding.',
      buttonText: 'Download & Install APK (22.2 MB)',
      url: 'downloads/almai-predictor-android.apk',
      filename: 'ALMAI-Predictor-v1.5.apk',
      showAlt: true,
      steps: [
        '<strong>1.</strong> Tap <em>Download &amp; Install APK</em> below.',
        '<strong>2.</strong> Open the downloaded <code>ALMAI-Predictor-v1.5.apk</code> file.',
        '<strong>3.</strong> Allow installs from browser if prompted, then tap <em>Install</em>.'
      ]
    },
    ios: {
      tag: 'IOS • IPHONE & IPAD',
      title: 'Install ALMAI PREDICTOR on iOS',
      description: 'Get the iOS release invite or instant WhatsApp installation assistance for your iPhone or iPad.',
      buttonText: 'Request iOS Invite on WhatsApp',
      url: 'https://wa.me/447455909204?text=Hello%20ALMAI%20PREDICTOR%2C%20I%20would%20like%20the%20iOS%20install%20link.',
      filename: null,
      showAlt: false,
      steps: [
        '<strong>1.</strong> Tap the button below to message our live support desk on WhatsApp.',
        '<strong>2.</strong> Receive your direct TestFlight / iOS installation invite.',
        '<strong>3.</strong> Or tap Safari Share &rarr; <em>Add to Home Screen</em> for instant access.'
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

  const prefersReducedMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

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
      installSteps.innerHTML = (info.steps || []).map((s) => '<div>' + s + '</div>').join('');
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
        modalAltLink.setAttribute('download', 'ALMAI-Predictor-v1.5-32bit.apk');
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

  // Interactive 3D hover tilt on cards (desktop pointer devices)
  if (!prefersReducedMotion) {
    document.querySelectorAll('.tilt-card').forEach((card) => {
      card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = (e.clientX - rect.left) / rect.width - 0.5;
        const y = (e.clientY - rect.top) / rect.height - 0.5;
        card.style.transform =
          'perspective(800px) rotateX(' + (-y * 9).toFixed(2) + 'deg) rotateY(' + (x * 9).toFixed(2) + 'deg) translateY(-5px)';
      });
      card.addEventListener('mouseleave', () => {
        card.style.transform = '';
      });
    });

    // Dynamic ambient particle constellation canvas
    const canvas = document.getElementById('bgParticles');
    if (canvas && canvas.getContext) {
      const ctx = canvas.getContext('2d');
      let width = 0;
      let height = 0;
      const particles = [];
      const colors = ['rgba(53,240,0,0.65)', 'rgba(0,229,255,0.6)', 'rgba(244,197,66,0.55)'];

      function resize() {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
      }
      resize();
      window.addEventListener('resize', resize, { passive: true });

      const count = Math.min(48, Math.max(22, Math.floor(window.innerWidth / 28)));
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.45,
          vy: (Math.random() - 0.5) * 0.45,
          r: Math.random() * 2.1 + 0.9,
          color: colors[i % colors.length],
        });
      }

      function animateParticles() {
        ctx.clearRect(0, 0, width, height);
        for (let i = 0; i < particles.length; i++) {
          const p = particles[i];
          p.x += p.vx;
          p.y += p.vy;
          if (p.x < 0) p.x = width;
          if (p.x > width) p.x = 0;
          if (p.y < 0) p.y = height;
          if (p.y > height) p.y = 0;

          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fillStyle = p.color;
          ctx.fill();

          for (let j = i + 1; j < particles.length; j++) {
            const q = particles[j];
            const dx = p.x - q.x;
            const dy = p.y - q.y;
            const dist = Math.hypot(dx, dy);
            if (dist < 115) {
              ctx.beginPath();
              ctx.moveTo(p.x, p.y);
              ctx.lineTo(q.x, q.y);
              ctx.strokeStyle = 'rgba(0, 229, 255, ' + ((1 - dist / 115) * 0.14).toFixed(3) + ')';
              ctx.lineWidth = 0.8;
              ctx.stroke();
            }
          }
        }
        window.requestAnimationFrame(animateParticles);
      }
      window.requestAnimationFrame(animateParticles);
    }
  }

  // Highlight active nav item + update top scroll progress bar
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

    if (scrollProgress) {
      const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const pct = Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100));
      scrollProgress.style.width = pct.toFixed(2) + '%';
    }
  }, { passive: true });
})();
