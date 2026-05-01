import './Card.css'

/**
 * Card component — 16px radius, subtle border + soft shadow.
 * Supports clickable variant with hover lift effect.
 */
export default function Card({
  children,
  variant = 'default',
  padding = 'md',
  hoverable = false,
  className = '',
  onClick,
  ...props
}) {
  const Tag = onClick ? 'button' : 'div'
  const classes = [
    'card',
    `card--${variant}`,
    `card--pad-${padding}`,
    hoverable || onClick ? 'card--hoverable' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <Tag className={classes} onClick={onClick} {...props}>
      {children}
    </Tag>
  )
}

/** Sub-components for structured cards */
Card.Header = function CardHeader({ children, className = '' }) {
  return <div className={`card__header ${className}`}>{children}</div>
}

Card.Body = function CardBody({ children, className = '' }) {
  return <div className={`card__body ${className}`}>{children}</div>
}

Card.Footer = function CardFooter({ children, className = '' }) {
  return <div className={`card__footer ${className}`}>{children}</div>
}
