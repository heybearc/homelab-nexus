<?php

use Leantime\Core\Events\EventDispatcher;

$brandLogo = '/userfiles/cloudigan-logo.png';

EventDispatcher::add_filter_listener('leantime.domain.auth.*.welcomeText', function () {
    return '<h1 class="mainWelcome">Welcome back</h1>';
}, 20);

EventDispatcher::add_filter_listener('leantime.domain.auth.*.belowWelcomeText', function () use ($brandLogo) {
    $logo = htmlspecialchars($brandLogo, ENT_QUOTES, 'UTF-8');

    return <<<HTML
<div class="socialProofContent">
    <p class="cloudigan-login-line">Projects, tasks, and time for Cloudigan IT Solutions.</p>
</div>
<style>
body.loginpage {
    --accent1: #0c4a7a;
    --accent2: #2ba0ff;
    --accent1-color: #ffffff;
    --main-action-bg: #1d6baa;
    --main-action-color: #ffffff;
    --main-action-hover-bg: #164e7d;
    --header-gradient: #ffffff;
}
body.loginpage .header.hidden-gt-sm {
    background: #ffffff !important;
    border-bottom: 1px solid #d7e6f5;
}
body.loginpage .regLeft .logo {
    left: 32px !important;
    margin: 0 !important;
    top: 32px !important;
    width: calc(100% - 64px) !important;
}
body.loginpage .regLeft .logo a {
    display: block;
    width: 100%;
}
body.loginpage .regLeft .logo img {
    width: 100% !important;
    height: auto !important;
    max-width: none !important;
    background: #ffffff;
    border-radius: 16px;
    padding: 16px 20px;
    box-sizing: border-box;
    box-shadow: 0 10px 28px rgba(7, 30, 58, 0.22);
}
body.loginpage .header img {
    height: 64px !important;
    width: auto !important;
    max-width: 100% !important;
    background: #ffffff;
    border-radius: 12px;
    padding: 6px 12px;
    box-sizing: border-box;
}
body.loginpage .regpanelinner > a {
    display: flex;
    justify-content: center;
    width: 100%;
    max-width: 100%;
    margin: 0;
}
body.loginpage .regpanelinner > a img {
    display: block !important;
    width: 240px !important;
    height: auto !important;
    max-width: 78% !important;
    margin: 24px auto 16px !important;
    padding: 0 !important;
    background: transparent !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    object-fit: contain;
}
body.loginpage .socialProofContent {
    background: rgba(255, 255, 255, 0.16);
    color: #ffffff;
}
body.loginpage .cloudigan-login-line {
    margin: 0;
    font-style: normal;
    font-size: 18px;
    line-height: 1.45;
}
body.loginpage .regpanel {
    background: #ffffff;
    border-radius: 16px;
    box-shadow: 0 16px 40px rgba(12, 74, 122, 0.12);
}
body.loginpage .btn-primary,
body.loginpage .regpanelinner #login .btn {
    background: #1d6baa;
    border-color: #1d6baa;
    color: #ffffff;
}
body.loginpage .btn-primary:hover,
body.loginpage .regpanelinner #login .btn:hover {
    background: #164e7d;
    border-color: #164e7d;
}
/* Tall and narrow screens hide the side panel, then the form was left in the right column and clipped. */
@media (max-width: 1200px), (orientation: portrait) {
    body.loginpage .row .regLeft {
        display: none !important;
    }
    body.loginpage .header.hidden-gt-sm {
        display: flex;
        align-items: center;
        padding: 12px 16px !important;
    }
    body.loginpage .header img {
        height: 48px !important;
        width: auto !important;
        max-width: min(280px, 72vw) !important;
        box-shadow: none;
        margin: 0 !important;
    }
    body.loginpage .row .regRight {
        display: flex !important;
        align-items: flex-start !important;
        justify-content: center !important;
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        margin: 0 !important;
        padding: 24px 16px 48px !important;
        box-sizing: border-box !important;
    }
    body.loginpage .regpanel,
    body.loginpage .regpanelinner,
    body.loginpage .regcontent {
        width: min(440px, calc(100vw - 32px)) !important;
        max-width: calc(100vw - 32px) !important;
        min-width: 0 !important;
        margin-left: auto !important;
        margin-right: auto !important;
        box-sizing: border-box !important;
    }
    body.loginpage .regpanelinner > a {
        width: 100% !important;
        max-width: 100% !important;
    }
    body.loginpage .regpanelinner input,
    body.loginpage .regpanelinner .btn {
        max-width: 100% !important;
        box-sizing: border-box !important;
    }
}
@media (max-width: 1200px) {
    body.loginpage .regpanelinner > a { display: none; }
}
</style>
<script>
document.addEventListener("DOMContentLoaded", function () {
    var logo = "{$logo}";
    var favicon = "/userfiles/cloudigan-favicon.png?v=2";
    var touchIcon = "/userfiles/cloudigan-apple-touch.png?v=2";
    document.querySelectorAll('link[rel="shortcut icon"], link[rel="icon"]').forEach(function (link) {
        link.href = favicon;
    });
    document.querySelectorAll('link[rel="apple-touch-icon"]').forEach(function (link) {
        link.href = touchIcon;
    });
    document.querySelectorAll("body.loginpage .regLeft .logo img, body.loginpage .header img, body.loginpage .regpanelinner > a img").forEach(function (img) {
        img.src = logo;
        img.alt = "Cloudigan IT Solutions";
    });
});
</script>
HTML;
}, 20);
