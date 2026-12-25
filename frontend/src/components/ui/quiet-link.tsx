'use client';

import NextLink from 'next/link';
import type { ComponentProps } from 'react';

/**
 * Next.js <Link> with prefetch permanently off.
 *
 * Every background prefetch Next.js fires (viewport + hover) is a separate
 * request to this origin, and on the hosting free tier those requests count
 * against the daily allowance and can trip the host's burst rate limiter
 * (429s). Navigation is cheap enough to fetch on click.
 */
export function QuietLink(props: ComponentProps<typeof NextLink>) {
    return <NextLink {...props} prefetch={false} />;
}
