(function () {
  const gallerySelector = '[data-configurator-gallery]';
  const slideDuration = 5000;

  function init() {
    if (!document.querySelector(gallerySelector)) return;

    let gallery;
    let slides;
    let sections;
    let dots;
    let status;
    let previous;
    let next;
    let rotationControl;
    let activeGroup;
    let activeSection;
    let activeSlides;
    let activeIndex;
    let activeKey;
    let frame = 0;
    let timer = 0;
    let inView = false;
    let playbackPreference;
    const positions = new Map();
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const hoverPointer = window.matchMedia('(any-hover: hover)');

    function autoplayEnabled() {
      return playbackPreference ?? !reducedMotion.matches;
    }

    function syncAutoplay(restart = false) {
      const enabled = autoplayEnabled();
      if (!gallery || !rotationControl) return;
      rotationControl.setAttribute('aria-label',
        enabled ? rotationControl.dataset.galleryPause : rotationControl.dataset.galleryPlay);
      rotationControl.dataset.galleryPlaying = String(enabled);

      const canAdvance = enabled && activeSlides?.length > 1 && inView && !document.hidden &&
        !(hoverPointer.matches && gallery.matches(':hover')) && !gallery.querySelector(':focus-visible');
      if (restart || !canAdvance) {
        window.clearTimeout(timer);
        timer = 0;
      }
      if (canAdvance && !timer) {
        timer = window.setTimeout(() => {
          timer = 0;
          showSlide((activeIndex + 1) % activeSlides.length, true, false);
        }, slideDuration);
      }
    }

    const visibility = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.target === gallery) inView = entry.isIntersecting && entry.intersectionRatio >= 0.5;
      }
      syncAutoplay();
    }, { threshold: 0.5 });

    function slidesFor(group) {
      const model = gallery.dataset.galleryModel;
      return slides.filter((slide) => slide.dataset.gallerySlide === group &&
        (!slide.dataset.galleryFor || slide.dataset.galleryFor === model));
    }

    function slideLabel(slide) {
      return slide.dataset.galleryLabel || slide.querySelector('img')?.alt || '';
    }

    function showSlide(index, animate, announce) {
      activeIndex = Math.max(0, Math.min(index, activeSlides.length - 1));
      positions.set(activeKey, activeIndex);
      const current = activeSlides[activeIndex];

      for (const slide of slides) {
        const isCurrent = slide === current;
        const entering = animate && isCurrent && slide.hidden;
        slide.hidden = !isCurrent;
        slide.classList.toggle('is-entering', entering);
      }
      for (const dot of dots.children) {
        if (Number(dot.dataset.galleryIndex) === activeIndex) dot.setAttribute('aria-current', 'true');
        else dot.removeAttribute('aria-current');
      }
      previous.disabled = activeIndex === 0;
      next.disabled = activeIndex === activeSlides.length - 1;
      if (announce && status) status.textContent = slideLabel(current);
      syncAutoplay(true);
    }

    function showGroup(group, view, sectionChanged, animate) {
      if (activeGroup === group) {
        if (sectionChanged && view) {
          const index = activeSlides.findIndex((slide) => slide.dataset.galleryView === view);
          if (index >= 0) showSlide(index, animate, false);
        }
        return;
      }
      const available = slidesFor(group);
      if (!available.length) return;
      activeGroup = group;
      activeSlides = available;
      activeKey = group + ':' + (available[0].dataset.galleryFor || '');
      gallery.dataset.galleryActive = group;
      gallery.toggleAttribute('data-gallery-single', available.length < 2);   // one picture: nothing to step through

      const buttons = available.map((slide, index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.galleryIndex = index;
        button.setAttribute('aria-label', slideLabel(slide) || String(index + 1));
        return button;
      });
      const restoreFocus = dots.contains(document.activeElement);
      dots.replaceChildren(...buttons);
      const preferred = available.findIndex((slide) => view && slide.dataset.galleryView === view);
      const remembered = sectionChanged && preferred >= 0 ? undefined : positions.get(activeKey);
      showSlide(remembered ?? Math.max(0, preferred), animate, false);
      if (restoreFocus) buttons[activeIndex].focus({ preventScroll: true });
    }

    function updateGroup(animate) {
      if (!gallery) return;
      const readingLine = window.innerHeight * 0.5;
      let currentSection;
      for (const section of sections) {
        if (section.getBoundingClientRect().top <= readingLine) currentSection = section;
      }
      const sectionName = currentSection?.getAttribute('aria-labelledby') ?? '';
      const sectionChanged = activeSection !== sectionName;
      activeSection = sectionName;
      const group = currentSection?.dataset.gallerySection ?? 'hardware';
      const view = currentSection ? currentSection.dataset.galleryView : 'front';
      showGroup(group, view, sectionChanged, animate);
    }

    function refresh() {
      if (gallery) visibility.unobserve(gallery);
      gallery = document.querySelector(gallerySelector);
      if (!gallery) return;
      inView = false;
      visibility.observe(gallery);
      gallery.addEventListener('pointerenter', () => syncAutoplay());
      gallery.addEventListener('pointerleave', () => syncAutoplay());
      slides = Array.from(gallery.querySelectorAll('[data-gallery-slide]'));
      sections = document.querySelectorAll('[data-gallery-section]');
      dots = gallery.querySelector('[data-gallery-dots]');
      status = gallery.querySelector('[data-gallery-status]');
      previous = gallery.querySelector('[data-gallery-step="-1"]');
      next = gallery.querySelector('[data-gallery-step="1"]');
      rotationControl = gallery.querySelector('[data-gallery-toggle]');
      activeGroup = null;
      activeSlides = [];
      updateGroup(false);
    }

    function requestUpdate() {
      if (frame) return;
      frame = window.requestAnimationFrame(() => {
        frame = 0;
        updateGroup(true);
        syncAutoplay();
      });
    }

    document.addEventListener('click', (event) => {
      const control = event.target.closest('[data-gallery-step], [data-gallery-index], [data-gallery-toggle]');
      if (!control || !gallery?.contains(control) || control.disabled) return;
      if (control === rotationControl) {
        playbackPreference = !autoplayEnabled();
        syncAutoplay(true);
        return;
      }
      const index = control.hasAttribute('data-gallery-step')
        ? activeIndex + Number(control.dataset.galleryStep)
        : Number(control.dataset.galleryIndex);
      if (index !== activeIndex) showSlide(index, true, true);
    });

    document.addEventListener('keydown', (event) => {
      if (!gallery?.contains(event.target) || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
      event.preventDefault();
      const index = activeIndex + (event.key === 'ArrowLeft' ? -1 : 1);
      if (index >= 0 && index < activeSlides.length) showSlide(index, true, true);
    });

    window.addEventListener('scroll', requestUpdate, { passive: true });
    window.addEventListener('resize', requestUpdate);
    document.addEventListener('focusin', requestUpdate);
    document.addEventListener('focusout', requestUpdate);
    document.addEventListener('visibilitychange', () => syncAutoplay());
    reducedMotion.addEventListener('change', () => syncAutoplay());
    document.addEventListener('mb:paint', refresh);
    refresh();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();
