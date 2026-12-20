import type { LucideIcon } from "lucide-react";
import { Inbox } from "lucide-react";

export default function EmptyState({
  title,
  description,
  icon: Icon = Inbox,
}: {
  title: string;
  description: string;
  icon?: LucideIcon;
}) {
  return (
    <div className="empty-state" role="status">
      <span aria-hidden="true" className="empty-state-icon">
        <Icon size={22} strokeWidth={1.8} />
      </span>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}
