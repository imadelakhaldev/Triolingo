function isStandalone() {
    return window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
}

function detectPlatform() {
    const ua = navigator.userAgent.toLowerCase();
    const isIpadOS = navigator.maxTouchPoints > 1 && /macintosh/.test(ua); // iPadOS reports as Mac
    if (/iphone|ipad|ipod/.test(ua) || isIpadOS) return 'apple-mobile';
    if (/macintosh/.test(ua)) return 'apple-desktop';
    return 'chrome'; // Android, Windows, macOS Chrome/Edge
}

const pwaInstall = document.getElementById('pwa-install');
pwaInstall.externalPromptEvent = window.promptEvent;

function forceStyle(style) {
    switch (style) {
        case 'apple-mobile':
            pwaInstall.isAppleDesktopPlatform = false;
            pwaInstall.isAppleMobilePlatform = true;
            break;
        case 'apple-desktop':
            pwaInstall.isAppleMobilePlatform = false;
            pwaInstall.isAppleDesktopPlatform = true;
            break;
        case 'chrome':
            pwaInstall.isAppleMobilePlatform = false;
            pwaInstall.isAppleDesktopPlatform = false;
            break;
    }
}

window.addEventListener('load', () => {
    if (isStandalone()) return;

    forceStyle(detectPlatform());

    setTimeout(() => pwaInstall.showDialog(), 3000);
});
