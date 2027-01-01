'use client';

import { useEffect } from 'react';
import { WhatsAppOrderPopup } from '@/components/layout/WhatsAppOrderPopup';
import { MessageCircle } from 'lucide-react';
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
            <WhatsAppOrderPopup />
            <a
                href="https://wa.me/917870053331?text=Hi%20Pranjay%2C%20I%20want%20wholesale%20rates%20for%20my%20shop%2Fsalon.%20Please%20send%20the%20price%20list."
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Order or ask wholesale rates on WhatsApp"
                className="fixed bottom-20 right-4 z-40 inline-flex items-center gap-2 rounded-full bg-[#25D366] px-4 py-3 text-sm font-bold text-white shadow-lg shadow-green-900/20 transition-transform active:scale-95 md:bottom-6 md:right-6"
            >
                <MessageCircle className="h-5 w-5" />
                <span>WhatsApp Order</span>
            </a>
        </>
    );
}
