/**
 * Switches between the light and dark themes.
 * Loaded before the page is drawn, so the saved theme never flashes.
 */
{
  const KEY = "myanimes-theme";
  const DURATION = 600;
  const root = document.documentElement;

  /** Storage can be disabled in the browser: the theme is then just not remembered. */
  const storage = (action) => {
    try {
      return action(localStorage);
    } catch {
      return null;
    }
  };

  /** Sets the theme read by css/theme.css. */
  const apply = (theme) => {
    root.dataset.theme = theme;
  };

  /** Reveals the new theme in a circle that grows from the button to the whole screen. */
  const growFrom = (button) => {
    const box = button.getBoundingClientRect();
    const x = box.left + box.width / 2;
    const y = box.top + box.height / 2;
    const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    const circle = (size) => `circle(${size}px at ${x}px ${y}px)`;
    root.animate(
      { clipPath: [circle(0), circle(radius)] },
      { duration: DURATION, easing: "ease-in-out", pseudoElement: "::view-transition-new(root)" },
    );
  };

  /** Switches to the other theme and remembers it. */
  const toggle = ({ currentTarget: button }) => {
    const theme = root.dataset.theme === "dark" ? "light" : "dark";
    storage((saved) => saved.setItem(KEY, theme));
    const animated = document.startViewTransition
      && !matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!animated) {
      apply(theme);
      return;
    }
    const transition = document.startViewTransition(() => apply(theme));
    // The browser skips the animation when the page is hidden. The theme still changes.
    transition.ready.then(() => growFrom(button), () => {});
  };

  apply(storage((saved) => saved.getItem(KEY)) === "dark" ? "dark" : "light");
  addEventListener("DOMContentLoaded", () => {
    document.getElementById("theme-button").addEventListener("click", toggle);
  });
}
