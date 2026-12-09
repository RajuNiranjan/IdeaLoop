import { cn } from "@/lib/utils";

/**
 * Modular Temporary Brand SVG Assets.
 * Replace the SVG paths inside `BrandMark` when final brand assets are ready.
 * Uses CSS variables (`--brand-primary`, `--brand-secondary`) so it automatically
 * adapts to any future color palette or theme mode.
 */

interface BrandMarkProps {
  className?: string;
  size?: "sm" | "md" | "lg";
}

export function BrandMark({ className, size = "md" }: BrandMarkProps) {
  const sizeClasses = {
    sm: "h-8 w-8 rounded-xl",
    md: "h-9 w-9 rounded-xl",
    lg: "h-12 w-12 rounded-2xl",
  }[size];

  return (
    <div
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden border border-white/15 shadow-sm",
        sizeClasses,
        className
      )}
      style={{
        background:
          "linear-gradient(135deg, var(--brand-primary) 0%, var(--brand-secondary) 100%)",
      }}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="h-[62%] w-[62%] text-white"
      >
        {/* Geometric AI Loop + Neural Sparkle */}
        <path
          d="M11.5 21.5C7.91015 21.5 5 18.5899 5 15C5 11.4101 7.91015 8.5 11.5 8.5C13.95 8.5 15.65 9.95 16 10.5C16.35 9.95 18.05 8.5 20.5 8.5C24.0899 8.5 27 11.4101 27 15C27 18.5899 24.0899 21.5 20.5 21.5C18.05 21.5 16.35 20.05 16 19.5C15.65 20.05 13.95 21.5 11.5 21.5Z"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="11.5" cy="15" r="2" fill="currentColor" />
        <path
          d="M21 11.5L21.6 13.4L23.5 14L21.6 14.6L21 16.5L20.4 14.6L18.5 14L20.4 13.4L21 11.5Z"
          fill="currentColor"
        />
      </svg>
    </div>
  );
}

interface BrandLogoProps {
  collapsed?: boolean;
  subtitle?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

export function BrandLogo({
  collapsed = false,
  subtitle = "InnovateX 2026",
  size = "md",
  className,
}: BrandLogoProps) {
  return (
    <div className={cn("flex items-center gap-2.5 overflow-hidden", className)}>
      <BrandMark size={size} />
      {!collapsed ? (
        <div className="flex min-w-0 flex-col">
          <div className="flex items-center gap-1.5">
            <span className="truncate font-display text-sm font-bold tracking-tight text-foreground">
              IdeaLoop
            </span>
            <span className="rounded-full bg-accent px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-accent-foreground">
              AI
            </span>
          </div>
          {subtitle ? (
            <span className="truncate text-[10px] font-medium tracking-wide text-muted-foreground">
              {subtitle}
            </span>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
