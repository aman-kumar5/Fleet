import * as Dialog from "@radix-ui/react-dialog"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"
import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"
import { X, AlertCircle, LoaderCircle } from "lucide-react"
import type { ButtonHTMLAttributes, ReactNode } from "react"

export function cn(...values: ClassValue[]) { return twMerge(clsx(values)) }

const buttonVariants = cva("ui-button", {
  variants: {
    variant: { default: "button-primary", outline: "button-outline", ghost: "button-ghost", subtle: "button-subtle" },
    size: { default: "", sm: "button-sm", icon: "button-icon" },
  },
  defaultVariants: { variant: "default", size: "default" },
})
type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof buttonVariants> & { asChild?: boolean }
export function Button({ className, variant, size, asChild, ...props }: ButtonProps) {
  const Component = asChild ? Slot : "button"
  return <Component className={cn(buttonVariants({ variant, size }), className)} {...props} />
}

export function Sheet({ open, onOpenChange, title, description, children }: {
  open: boolean; onOpenChange: (open: boolean) => void; title: string; description?: string; children: ReactNode
}) {
  return <Dialog.Root open={open} onOpenChange={onOpenChange}>
    <Dialog.Portal>
      <Dialog.Overlay className="sheet-overlay" />
      <Dialog.Content className="sheet-content" {...(!description ? { "aria-describedby": undefined } : {})}>
        <div className="sheet-heading">
          <div><Dialog.Title className="sheet-title">{title}</Dialog.Title>
            {description && <Dialog.Description className="muted">{description}</Dialog.Description>}
          </div>
          <Dialog.Close asChild><Button variant="ghost" size="icon" aria-label="Close panel"><X size={18} /></Button></Dialog.Close>
        </div>
        <div className="sheet-body">{children}</div>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: string }) {
  return <span className={"badge badge-" + tone}><span className="badge-dot" />{children}</span>
}
export function Provenance({ value = "SYNTHETIC_OPERATIONAL" }: { value?: string }) {
  return <span className="provenance">{value.replaceAll("_", " ")}</span>
}
export function Loading() {
  return <div className="state-box"><LoaderCircle className="spin" size={20} /> Loading evidence…</div>
}
export function ErrorState({ message, retry }: { message: string; retry?: () => void }) {
  return <div className="state-box error-state"><AlertCircle size={20} /><span>{message}</span>
    {retry && <Button variant="outline" size="sm" onClick={retry}>Retry</Button>}</div>
}
export function Empty({ children = "No matching records." }: { children?: ReactNode }) {
  return <div className="state-box">{children}</div>
}
export function Panel({ title, subtitle, action, children, className = "" }: {
  title: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string
}) {
  return <section className={"panel " + className}><div className="panel-heading">
    <div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}
  </div>{children}</section>
}
