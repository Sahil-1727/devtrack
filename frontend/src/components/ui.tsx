import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...values: Parameters<typeof clsx>) { return twMerge(clsx(...values)) }
const buttonStyle = cva('ui-button', { variants: { variant: { primary: 'ui-button-primary', secondary: 'ui-button-secondary', quiet: 'ui-button-quiet', danger: 'ui-button-danger' } }, defaultVariants: { variant: 'primary' } })
export function Button({ asChild = false, variant, className, children, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof buttonStyle> & { asChild?: boolean; children: ReactNode }) {
  const Component = asChild ? Slot : 'button'
  return <Component className={cn(buttonStyle({ variant }), className)} {...props}>{children}</Component>
}
export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) { return <input className={cn('ui-input', className)} {...props} /> }
export function SectionLabel({ children }: { children: ReactNode }) { return <span className="section-label">{children}</span> }
