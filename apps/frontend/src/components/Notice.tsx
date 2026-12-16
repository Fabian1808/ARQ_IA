import type { ReactNode } from "react";

export type NoticeKind = "error" | "info" | "success";

interface NoticeProps {
  kind: NoticeKind;
  title?: string;
  children: ReactNode;
  onClose?: () => void;
}

export function Notice({ kind, title, children, onClose }: NoticeProps) {
  const role = kind === "error" ? "alert" : "status";
  return (
    <div className={`notice notice--${kind}`} role={role}>
      <div className="notice__body">
        {title ? <strong className="notice__title">{title}</strong> : null}
        <div className="notice__content">{children}</div>
      </div>
      {onClose ? (
        <button
          type="button"
          className="notice__close"
          onClick={onClose}
          aria-label="Cerrar aviso"
        >
          ×
        </button>
      ) : null}
    </div>
  );
}
