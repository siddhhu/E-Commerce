'use client';

import { useEffect } from 'react';
import { LaunchPromoModal } from '@/components/layout/LaunchPromoModal';
import { NativeAppController } from '@/components/native/NativeAppController';
import { NetworkStatusBanner } from '@/components/native/NetworkStatusBanner';
import { useIsNativeApp } from '@/hooks/use-is-native-app';
import { getCapacitorPlugins } from '@/lib/native/capacitor-bridge';

/**
 * Global app polish: native shell setup, launch promo.
 *
 * NOTE: do not add client-side prefetching or "warm-up" fetches here.
 * Every request the browser makes to this origin is billed against the
 * hosting request allowance, so extra speculative requests per page view
 * (route prefetch links, duplicate bootstrap calls) drain it fast.
 */
export function AppExperienceProvider({ children }: { children: React.ReactNode }) {
    const isNative = useIsNativeApp();

    useEffect(() => {
        if (!isNative) return;

        const plugins = getCapacitorPlugins();
        void plugins?.StatusBar?.setStyle({ style: 'LIGHT' });
        void plugins?.StatusBar?.setBackgroundColor({ color: '#ffffff' });
        void plugins?.SplashScreen?.hide({ fadeOutDuration: 300 });
    }, [isNative]);

    return (
        <>
            <NativeAppController />
            <NetworkStatusBanner />
            {children}
            <LaunchPromoModal />
        </>
    );
}
