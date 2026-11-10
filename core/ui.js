// Shared presentation helpers. Preserve text safely when adding an icon.
function nvIcon(name) {
    if (!/^[a-z-]+$/.test(name)) return '';
    return `<svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-${name}"></use></svg>`;
}

function nvSetLabel(element, name, label) {
    if (!element) return;
    element.innerHTML = nvIcon(name);
    element.append(document.createTextNode(' ' + label));
}

const nvBusyLabels = new WeakMap();
function nvSetBusy(button, busy, label = 'Đang xử lý…') {
    if (!button) return;
    if (busy) {
        if (nvBusyLabels.has(button)) return;
        nvBusyLabels.set(button, { html: button.innerHTML, disabled: button.disabled });
        button.disabled = true;
        button.setAttribute('aria-busy', 'true');
        button.innerHTML = '<span class="nv-spinner" aria-hidden="true"></span>';
        button.append(document.createTextNode(' ' + label));
    } else if (nvBusyLabels.has(button)) {
        const previous = nvBusyLabels.get(button);
        button.innerHTML = previous.html;
        button.disabled = previous.disabled;
        button.removeAttribute('aria-busy');
        nvBusyLabels.delete(button);
    }
}

// Keep custom theme buttons readable for any color picked in Settings.
function nvSyncAccent() {
    const body = document.body;
    ['--nv-on-accent', '--nv-positive', '--nv-accent-hover'].forEach(name => body.style.removeProperty(name));
    if (body.getAttribute('data-bs-style') !== 'custom') return;
    const styles = getComputedStyle(body);
    const parse = value => /^#[0-9a-f]{6}$/i.test(value) ? [1, 3, 5].map(i => parseInt(value.slice(i, i + 2), 16)) : null;
    const accent = parse(styles.getPropertyValue('--primary-accent').trim());
    const surface = parse(styles.getPropertyValue('--bg-card').trim());
    if (!accent || !surface) return;
    const luminance = color => color.map(channel => {
        const s = channel / 255;
        return s <= .04045 ? s / 12.92 : ((s + .055) / 1.055) ** 2.4;
    }).reduce((sum, value, i) => sum + value * [.2126, .7152, .0722][i], 0);
    const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + .05) / (Math.min(luminance(a), luminance(b)) + .05);
    const dark = [16, 23, 0], white = [255, 255, 255];
    const darkLabel = contrast(accent, dark) >= contrast(accent, white);
    body.style.setProperty('--nv-on-accent', darkLabel ? '#101700' : '#ffffff');
    body.style.setProperty('--nv-accent-hover', `color-mix(in srgb, var(--nv-accent), ${darkLabel ? 'white' : 'black'} 10%)`);
    const target = body.classList.contains('dark-mode') ? white : dark;
    let text = accent;
    for (let step = 1; contrast(text, surface) < 4.5 && step <= 20; step++) {
        text = accent.map((channel, i) => Math.round(channel + (target[i] - channel) * step / 20));
    }
    body.style.setProperty('--nv-positive', `rgb(${text.join(',')})`);
}
