'use client';

import { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { Loader2, Phone, ArrowLeft } from 'lucide-react';
import { RecaptchaVerifier, signInWithPhoneNumber, ConfirmationResult } from 'firebase/auth';

import { auth } from '@/lib/firebase';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import { authApi } from '@/lib/api';
import { useAuthStore } from '@/store/auth-store';
import { isNativeApp } from '@/lib/is-native-app';
import { ShopShell } from '@/components/layout/ShopShell';
import { useIsNativeApp } from '@/hooks/use-is-native-app';
import { cn } from '@/lib/utils';

declare global {
    interface Window {
        recaptchaVerifier: any;
    }
    const grecaptcha: any;
}

import { Suspense } from 'react';

function LoginForm() {
    const router = useRouter();
    const { toast } = useToast();
    const { setUser, setTokens } = useAuthStore();
    const isNative = useIsNativeApp();

    const searchParams = useSearchParams();
    const redirectUrl = searchParams.get('redirect') || '/';

    const [step, setStep] = useState<'phone' | 'otp'>('phone');
    const [phone, setPhone] = useState('');
    const [otp, setOtp] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [confirmationResult, setConfirmationResult] = useState<ConfirmationResult | null>(null);

    useEffect(() => {
        if (searchParams.get('expired') === 'true') {
            toast({
                title: 'Session Expired',
                description: 'Token expired please login again',
                variant: 'destructive',
            });
            // Clean up the URL
            const url = new URL(window.location.href);
            url.searchParams.delete('expired');
            window.history.replaceState({}, '', url);
        }
    }, [searchParams, toast]);

    useEffect(() => {
        if (!auth) {
            console.error('CRITICAL: Firebase API Key is missing from environment variables!');
        }

        // Cleanup function for recaptcha
        return () => {
            if (window.recaptchaVerifier) {
                try {
                    window.recaptchaVerifier.clear();
                    window.recaptchaVerifier = null;
                } catch (e) {
                    console.error('Error clearing recaptcha:', e);
                }
            }
        };
    }, []);

    const initRecaptcha = async () => {
        if (!auth) {
            throw new Error('Firebase is not configured. Please check Firebase web config.');
        }

        // A previous verifier leaves its rendered widget inside the anchor, and a
        // second render throws "reCAPTCHA has already been rendered in this element".
        // Always start from a clean anchor so retrying Send OTP works.
        if (window.recaptchaVerifier) {
            try { window.recaptchaVerifier.clear(); } catch (e) { /* ignore */ }
            window.recaptchaVerifier = null;
        }
        const anchorEl = document.getElementById('recaptcha-anchor');
        if (anchorEl) anchorEl.innerHTML = '';

        if (!window.recaptchaVerifier) {
            try {
                const useVisibleRecaptcha = isNativeApp();
                window.recaptchaVerifier = new RecaptchaVerifier(auth, 'recaptcha-anchor', {
                    'size': useVisibleRecaptcha ? 'normal' : 'invisible',
                    'callback': (response: any) => {
                        // Auto-resolved
                    },
                    'expired-callback': () => {
                        if (window.recaptchaVerifier) {
                            try { window.recaptchaVerifier.clear(); window.recaptchaVerifier = null; } catch (e) {}
                        }
                    }
                });
            } catch (e) {
                console.error('Recaptcha Init Error:', e);
                throw e;
            }
        }
        await window.recaptchaVerifier.render();
        return window.recaptchaVerifier;
    };

    const formatPhoneNumber = (number: string) => {
        const digits = number.replace(/\D/g, '');
        if (digits.length === 10) return `+91${digits}`;
        if (digits.length === 11 && digits.startsWith('0')) return `+91${digits.slice(1)}`;
        if (digits.length === 12 && digits.startsWith('91')) return `+${digits}`;
        if (number.trim().startsWith('+') && digits.length >= 10) return `+${digits}`;
        return `+${digits}`;
    };

    const handleSendOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!phone) return;

        setIsLoading(true);
        try {
            const formattedPhone = formatPhoneNumber(phone);
            if (!/^\+91[6-9]\d{9}$/.test(formattedPhone)) {
                throw new Error('Please enter a valid 10 digit Indian mobile number.');
            }
            const appVerifier = await initRecaptcha();

            const confirmation = await signInWithPhoneNumber(auth, formattedPhone, appVerifier);
            setConfirmationResult(confirmation);

            toast({
                title: 'OTP Sent',
                description: 'Check your phone for the verification code.',
            });
            
            // Explicitly clear recaptcha to remove it from the page
            if (window.recaptchaVerifier) {
                try {
                    window.recaptchaVerifier.clear();
                    window.recaptchaVerifier = null;
                } catch (e) {
                    console.error('Error clearing recaptcha after send:', e);
                }
            }
            
            setStep('otp');
        } catch (error: any) {
            console.error('SMS Send Error:', error);

            // If it's an app-credential error, it's often fixed by clearing the verifier
            if (window.recaptchaVerifier) {
                try {
                    window.recaptchaVerifier.clear();
                    window.recaptchaVerifier = null;
                } catch (e) { }
            }

            let errorMessage = 'Failed to send OTP. Try again.';
            if (error.code === 'auth/invalid-app-credential') {
                const currentOrigin = typeof window !== 'undefined' ? window.location.origin : 'your domain';
                errorMessage = `Firebase Error: Invalid App Credential. This means Firebase is rejecting your request.
                Please ensure:
                1. Your exact domain (${currentOrigin}) is in the 'Authorized Domains' list in the Firebase Console.
                2. Your API Key is NOT restricted in the Google Cloud Console (console.cloud.google.com/apis/credentials).
                3. The 'Identity Toolkit API' is enabled in your Google Cloud Project.
                4. If you recently changed these settings, please wait 5-10 minutes and try again.`;
            } else if (error.code === 'auth/captcha-check-failed') {
                errorMessage = 'reCAPTCHA check failed. Please refresh and try again. Ensure reCAPTCHA is not blocked by your browser extensions.';
            } else if (error.code === 'auth/too-many-requests') {
                errorMessage = 'Too many requests. SMS delivery to this number has been temporarily blocked by Firebase.';
            }

            toast({
                title: 'Error',
                description: errorMessage,
                variant: 'destructive',
            });
        } finally {
            setIsLoading(false);
        }
    };

    const handleVerifyOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!otp || !confirmationResult) return;

        setIsLoading(true);
        try {
            // Verify with Firebase
            const result = await confirmationResult.confirm(otp);
            const user = result.user;
            const idToken = await user.getIdToken();

            // Send Firebase token to our backend
            const response = await authApi.verifyFirebaseToken(idToken);

            setUser(response.user);
            setTokens(response.access_token, response.refresh_token);

            const u = response.user;
            const sellerStatus = u.seller_status;
            const isSeller = u.user_type === 'seller';
            const hasName = u.full_name && u.full_name.trim() !== '' && u.full_name !== u.phone;

            // Step 1: New user with no name → always go to profile setup first
            if (!hasName) {
                router.push('/profile/setup');
                return;
            }

            // Step 2: Seller routing based on approval status
            if (isSeller) {
                if (sellerStatus === 'pending' || sellerStatus === 'rejected') {
                    router.push('/seller/pending');
                    return;
                }
                if (sellerStatus === 'approved') {
                    router.push('/admin');
                    return;
                }
                // seller with 'none' status → profile setup to upload doc
                if (!sellerStatus || sellerStatus === 'none') {
                    router.push('/profile/setup');
                    return;
                }
            }

            // Step 3: Customer or fallback → original redirect or home
            if (redirectUrl && redirectUrl !== '/') {
                router.push(redirectUrl);
            } else {
                router.push('/');
            }
        } catch (error: any) {
            toast({
                title: 'Error',
                description: error.message || 'Invalid OTP',
                variant: 'destructive',
            });
        } finally {
            setIsLoading(false);
        }
    };

    const card = (
        <Card className="w-full max-w-md">
                <CardHeader className="space-y-1 text-center">
                    <Link href="/" className="inline-block mb-4">
                        <span className="text-3xl font-bold bg-gradient-to-r from-primary to-pink-500 bg-clip-text text-transparent">
                            Pranjay
                        </span>
                    </Link>
                    <CardTitle className="text-2xl">
                        {step === 'phone' ? 'Welcome back' : 'Enter verification code'}
                    </CardTitle>
                    <CardDescription>
                        {step === 'phone'
                            ? 'Enter your phone number to receive a verification code'
                            : `We sent a code to ${phone}`}
                    </CardDescription>
                    {step === 'phone' && (
                        <div className="mt-3 rounded-lg border border-rose-100 bg-rose-50 px-3 py-2 text-sm text-rose-700 text-center space-y-1">
                            <p className="font-semibold">🎁 Free product on your first order</p>
                            <p className="text-xs text-rose-600">Register in 30 seconds. After signup, message us on WhatsApp to claim your free product.</p>
                            <a
                                href="https://wa.me/919304935670?text=Hi%20Pranjay%2C%20I%20just%20registered%20and%20want%20to%20claim%20my%20free%20product."
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-block mt-1 text-xs font-bold text-white bg-[#25D366] rounded-full px-3 py-1 hover:bg-[#1eb85a]"
                            >
                                Claim on WhatsApp
                            </a>
                        </div>
                    )}
                </CardHeader>

                <CardContent>
                    <form 
                        onSubmit={handleSendOtp} 
                        className={`space-y-4 ${step !== 'phone' ? 'hidden' : ''}`}
                    >
                        <div className="space-y-2">
                            <Label htmlFor="phone">Phone Number</Label>
                            <div className="relative">
                                <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                                <Input
                                    id="phone"
                                    type="tel"
                                    placeholder="9876543210"
                                    className="pl-10"
                                    value={phone}
                                    onChange={(e) => setPhone(e.target.value.replace(/\D/g, ''))}
                                    required
                                />
                            </div>
                        </div>
                        
                        {/* Invisible reCAPTCHA anchor — must exist in DOM */}
                        <div id="recaptcha-anchor" className="absolute left-0 top-0 h-px w-px overflow-hidden opacity-0" />
                        
                        <Button type="submit" className="w-full" disabled={isLoading}>
                            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            Send OTP
                        </Button>
                    </form>

                    <form 
                        onSubmit={handleVerifyOtp} 
                        className={`space-y-4 ${step !== 'otp' ? 'hidden' : ''}`}
                    >
                        <div className="space-y-2">
                            <Label htmlFor="otp">Verification Code</Label>
                            <Input
                                id="otp"
                                type="text"
                                placeholder="Enter code"
                                className="text-center text-2xl tracking-[0.5em]"
                                maxLength={6}
                                value={otp}
                                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                                required
                            />
                        </div>
                        <Button type="submit" className="w-full" disabled={isLoading}>
                            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            Verify
                        </Button>
                        <Button
                            type="button"
                            variant="ghost"
                            className="w-full"
                            onClick={() => {
                                setStep('phone');
                                setOtp('');
                            }}
                        >
                            <ArrowLeft className="mr-2 h-4 w-4" />
                            Use different number
                        </Button>
                    </form>
                </CardContent>

                <CardFooter className="flex flex-col space-y-4">
                    <div className="text-sm text-muted-foreground text-center">
                        By continuing, you agree to our{' '}
                        <Link href="/terms" className="text-primary hover:underline">
                            Terms of Service
                        </Link>{' '}
                        and{' '}
                        <Link href="/privacy" className="text-primary hover:underline">
                            Privacy Policy
                        </Link>
                    </div>
                </CardFooter>
            </Card>
    );

    const shell = (
        <div className={cn(
            'flex min-h-[70vh] items-center justify-center p-4',
            !isNative && 'min-h-screen bg-gradient-to-br from-primary/10 via-background to-pink-100'
        )}>
            {card}
        </div>
    );

    if (isNative) {
        return <ShopShell hideBottomNav mainClassName="flex items-center justify-center">{shell}</ShopShell>;
    }

    return shell;
}

export default function LoginPage() {
    return (
        <Suspense fallback={
            <div className="min-h-screen flex items-center justify-center bg-background p-4">
                <Loader2 className="h-8 w-8 animate-spin text-primary" />
            </div>
        }>
            <LoginForm />
        </Suspense>
    );
}
