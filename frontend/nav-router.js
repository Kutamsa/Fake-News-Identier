/**
 * Smooth client-side router for VerifyIt (/, /game, /forensics).
 * Keeps <header class="studio-topbar"> and shared CSS mounted across tabs.
 */
(function () {
    const ROUTE_PATHS = new Set(["/", "/game", "/forensics"]);
    const pageCache = new Map();

    function normalizePath(href) {
        try {
            const u = new URL(href, window.location.origin);
            if (u.origin !== window.location.origin) return null;
            let p = u.pathname.replace(/\.html$/, "");
            if (p === "/index" || p === "") p = "/";
            return ROUTE_PATHS.has(p) ? p : null;
        } catch {
            return null;
        }
    }

    async function fetchPageHtml(path) {
        if (pageCache.has(path)) return pageCache.get(path);
        const res = await fetch(path, { credentials: "same-origin" });
        if (!res.ok) throw new Error("Failed to load " + path);
        const html = await res.text();
        pageCache.set(path, html);
        return html;
    }

    function updateNavActive(path) {
        document.querySelectorAll(".studio-nav-link").forEach((link) => {
            const lp = normalizePath(link.getAttribute("href"));
            const isActive = lp === path;
            link.classList.toggle("active", isActive);
            if (isActive) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    function runPageInit(doc, path) {
        // Run inline body scripts once per swap
        doc.querySelectorAll("body script:not([src])").forEach((oldScript) => {
            const s = document.createElement("script");
            s.textContent = oldScript.textContent;
            document.body.appendChild(s);
            s.remove();
        });

        if (path === "/") {
            if (typeof window.startRotatingSamples === "function") window.startRotatingSamples();
            if (typeof window.loadRecentVerifications === "function") window.loadRecentVerifications();
            if (typeof window.loadTrendingDebunks === "function") window.loadTrendingDebunks();
        } else if (path === "/game") {
            if (typeof window.initGamePage === "function") window.initGamePage();
        } else if (path === "/forensics") {
            if (window.lucide) window.lucide.createIcons();
        }
    }

    async function navigateTo(path, push = true) {
        try {
            const html = await fetchPageHtml(path);
            const doc = new DOMParser().parseFromString(html, "text/html");
            const newView = doc.querySelector("#app-view");
            const curView = document.querySelector("#app-view");
            if (!newView || !curView) {
                window.location.href = path;
                return;
            }

            // Apply page-specific <style> before swapping DOM
            document.querySelectorAll("style[data-spa-style]").forEach((s) => s.remove());
            doc.querySelectorAll("head style").forEach((st) => {
                const clone = document.createElement("style");
                clone.setAttribute("data-spa-style", path);
                clone.textContent = st.textContent;
                document.head.appendChild(clone);
            });

            curView.replaceWith(newView);
            document.title = doc.title;
            document.body.className = doc.body.className;

            if (push) history.pushState({ path }, "", path);
            updateNavActive(path);
            window.scrollTo({ top: 0, behavior: "instant" });

            if (path === "/" && typeof window.submitOmnibar !== "function") {
                const sc = document.createElement("script");
                sc.src = "/script.js";
                sc.onload = () => runPageInit(doc, path);
                document.head.appendChild(sc);
            } else {
                runPageInit(doc, path);
            }
        } catch {
            window.location.href = path;
        }
    }

    document.addEventListener("click", (e) => {
        const a = e.target.closest("a");
        if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target === "_blank") return;
        const path = normalizePath(a.getAttribute("href"));
        if (!path) return;
        e.preventDefault();
        if (path === normalizePath(window.location.pathname)) return;
        navigateTo(path, true);
    });

    window.addEventListener("popstate", () => {
        const path = normalizePath(window.location.pathname);
        if (path) navigateTo(path, false);
    });

    window.addEventListener("DOMContentLoaded", () => {
        const current = normalizePath(window.location.pathname) || "/";
        pageCache.set(current, document.documentElement.outerHTML);
        setTimeout(() => {
            ROUTE_PATHS.forEach((p) => {
                if (p !== current) fetchPageHtml(p).catch(() => {});
            });
        }, 300);
    });
})();
