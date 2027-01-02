import { Button } from '@radix-ui/themes';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';

interface NavItem {
  href: string;
  label: string;
  secondary?: boolean;
}

const NAV_ITEMS: readonly NavItem[] = [
  { href: '/search', label: 'Search' },
  { href: '/', label: 'Home' },
  { href: '/bills', label: 'Bills' },
  { href: '/members', label: 'Members' },
  { href: '/topics', label: 'Topics' },
  { href: '/parties', label: 'Parties' },
  { href: '/states', label: 'States' },
  { href: '/graph', label: 'Graph' },
  { href: '/admin/ingest', label: 'Admin', secondary: true },
];

const MENU_ID = 'primary-navigation';

function currentMark(href: string, pathname: string): 'page' | 'true' | undefined {
  if (pathname === href) return 'page';
  return href !== '/' && pathname.startsWith(`${href}/`) ? 'true' : undefined;
}

/** The main links: in a row on wide screens, behind a menu button on small ones. */
export function PrimaryNavigation() {
  const [open, setOpen] = useState(false);
  const { key, pathname } = useLocation();
  const container = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => setOpen(false), [key]);

  useEffect(() => {
    if (!open) return;
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape') return;
      setOpen(false);
      button.current?.focus();
    }
    function closeOutside(event: Event) {
      if (event.target instanceof Node && !container.current?.contains(event.target)) setOpen(false);
    }
    document.addEventListener('keydown', closeOnEscape);
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('focusin', closeOutside);
    return () => {
      document.removeEventListener('keydown', closeOnEscape);
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('focusin', closeOutside);
    };
  }, [open]);

  return (
    <div ref={container}>
      <Button
        ref={button}
        className="menu-button"
        variant="soft"
        size="3"
        aria-expanded={open}
        aria-controls={MENU_ID}
        onClick={() => setOpen(!open)}
      >
        Menu
      </Button>
      <nav id={MENU_ID} aria-label="Primary" className="primary-nav" data-open={open}>
        {NAV_ITEMS.map(({ href, label, secondary }) => (
          <Link
            key={href}
            to={href}
            className={secondary ? 'nav-link nav-link-secondary' : 'nav-link'}
            aria-current={currentMark(href, pathname)}
          >
            {label}
          </Link>
        ))}
      </nav>
    </div>
  );
}
