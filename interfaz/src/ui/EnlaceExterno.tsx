import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesEnlaceExterno {
  href: string;
  children: ReactNode;
  className?: string;
}

export function esUrlHttpsSegura(href: string): boolean {
  try {
    const parsed = new URL(href);
    return parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function EnlaceExterno({ href, children, className }: PropiedadesEnlaceExterno) {
  if (!esUrlHttpsSegura(href)) {
    return <span className={cn("text-texto-2", className)}>{children}</span>;
  }
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        "inline-flex items-center gap-1 text-acento underline decoration-dotted underline-offset-2 hover:opacity-85",
        className,
      )}
    >
      <span>{children}</span>
      <Icono nombre="ExternalLink" size={14} />
    </a>
  );
}
