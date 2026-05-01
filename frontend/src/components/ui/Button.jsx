import { forwardRef } from 'react'
import './Button.css'

/**
 * Button component with primary, secondary, outline, and ghost variants.
 * Follows ui-ux.md: min 44x44px touch target, loading feedback, active voice labels.
 */
const Button = forwardRef(function Button(
  {
    children,
    variant = 'primary',
    size = 'md',
    fullWidth = false,
    loading = false,
    icon: Icon,
    iconPosition = 'left',
    className = '',
    disabled,
    ...props
  },
  ref
) {
  const classes = [
    'btn',
    `btn--${variant}`,
    `btn--${size}`,
    fullWidth ? 'btn--full' : '',
    loading ? 'btn--loading' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <button ref={ref} className={classes} disabled={disabled || loading} {...props}>
      {loading && (
        <span className="btn__spinner" aria-hidden="true">
          <span className="btn__spinner-dot" />
          <span className="btn__spinner-dot" />
          <span className="btn__spinner-dot" />
        </span>
      )}
      {!loading && Icon && iconPosition === 'left' && (
        <Icon size={size === 'sm' ? 14 : 18} aria-hidden="true" />
      )}
      <span className="btn__label">{loading ? 'Loading…' : children}</span>
      {!loading && Icon && iconPosition === 'right' && (
        <Icon size={size === 'sm' ? 14 : 18} aria-hidden="true" />
      )}
    </button>
  )
})

export default Button
