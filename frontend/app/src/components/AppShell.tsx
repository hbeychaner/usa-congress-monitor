import { Box, Callout, Heading } from '@radix-ui/themes';
import { useEffect, useState } from 'react';

import { fetchReadiness } from '../api/system';

import { PrimaryNavigation } from './PrimaryNavigation';

import type { PropsWithChildren } from 'react';

export function AppShell({ children }: PropsWithChildren) {
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function checkHealth() {
      try {
        const health = await fetchReadiness();
        if (!cancelled) {
          setApiHealthy(health.status === 'ready');
        }
      } catch {
        if (!cancelled) {
          setApiHealthy(false);
        }
      }
    }

    checkHealth();
    const timer = window.setInterval(checkHealth, 30000);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  return (
    <Box className="app-shell">
      <header className="topbar">
        <Heading as="h1" size="4" className="brand">
          Congress Tracker
        </Heading>
        <PrimaryNavigation />
      </header>
      <div role="status">
        {apiHealthy === false && (
          <Callout.Root color="red" size="1" className="service-notice">
            <Callout.Text>The server is not ready, so pages may not load. This is checked every 30 seconds.</Callout.Text>
          </Callout.Root>
        )}
      </div>
      <Box asChild className="content">
        <main>{children}</main>
      </Box>
    </Box>
  );
}
