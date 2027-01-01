'use client';

import { useEffect, useState, useCallback } from 'react';
import { MessageCircle, X } from 'lucide-react';

const SESSION_KEY = 'pranjay-whatsapp-order-popup-seen';
const WA_NUMBER = '919304935670';
const WA_TEXT = 'Hi Pranjay, I have a query before placing an order. Please help. Also share the amazing discount and bulk order rates.';

export function WhatsAppOrderPopup() {
    const [visible, setVisible] = useState(false);

    useEffect(() => {
        if (typeof window === 'undefined') return;
        if (sessionStorage.getItem(SESSION_KEY)) return;
        const t = window.setTimeout(() => setVisible(true), 800);
        return () => window.clearTimeout(t);
    }, []);

    const dismiss = useCallback(() => {
        sessionStorage.setItem(SESSION_KEY, '1');
        setVisible(false);
    }, []);

    if (!visible) return null;

    return (
        <div
            className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-[3px]"
            role="dialog"
            aria-modal="true"
            aria-label="Order on WhatsApp"
        >
            <div className="relative w-full max-w-sm rounded-2xl bg-white shadow-2xl p-6 text-center">
                <button
                    type="button"
                    onClick={dismiss}
                    className="absolute right-3 top-3 grid h-9 w-9 place-items-center rounded-full text-slate-500 hover:bg-slate-100"
                    aria-label="Close"
                >
                    <X className="h-4 w-4" />
                </button>

                <div className="mx-auto mb-4 grid h-16 w-16 place-items-center rounded-full bg-[#25D366] text-white shadow-lg">
                    <MessageCircle className="h-8 w-8" />
                </div>

                <h2 className="text-xl font-bold text-slate-900">Any query before you order?</h2>
                <p className="mt-2 text-sm text-slate-600">
                    Message us on WhatsApp for any query before ordering. Get an amazing discount on bulk orders. Our team will reply with prices and delivery details.
                </p>

                <a
                    href={`https://wa.me/${WA_NUMBER}?text=${encodeURIComponent(WA_TEXT)}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={dismiss}
                    className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#25D366] px-4 py-3 text-sm font-bold text-white shadow-lg hover:bg-[#1eb85a] active:scale-[0.98]"
                >
                    <MessageCircle className="h-5 w-5" />
                    Chat on WhatsApp
                </a>

                <button
                    type="button"
                    onClick={dismiss}
                    className="mt-3 text-sm font-medium text-slate-500 hover:text-slate-700"
                >
                    Continue browsing
                </button>
            </div>
        </div>
    );
}
