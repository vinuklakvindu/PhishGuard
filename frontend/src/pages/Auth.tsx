import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { Link, Navigate, useLocation } from 'react-router-dom';
import type { z } from 'zod';
import { ApiError } from '@/api/client';
import { api } from '@/api/endpoints';
import { Button } from '@/components/ui/button';
import { Field } from '@/components/ui/field';
import { useAuth } from '@/lib/auth';
import { loginSchema, registerSchema } from '@/lib/schemas';

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const isRegister = mode === 'register';
  const { user, startSession } = useAuth();
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/dashboard';
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof registerSchema>>({
    resolver: zodResolver(isRegister ? registerSchema : loginSchema),
    defaultValues: { name: '', email: '', password: '' },
  });

  if (user) return <Navigate to={from} replace />;

  const submit = handleSubmit(async (values) => {
    try {
      startSession(await (isRegister ? api.register(values) : api.login(values)));
    } catch (error) {
      const apiError = error as ApiError;
      const fields = Object.entries(apiError.details ?? {});
      fields.forEach(([name, message]) => setError(name as 'email', { message }));
      if (!fields.length) setError('root', { message: apiError.message });
    }
  });

  return (
    <div className="mx-auto max-w-sm py-8">
      <h1>{isRegister ? 'Create your account' : 'Sign in'}</h1>
      <form onSubmit={submit} noValidate className="card mt-4 space-y-4 p-6">
        {isRegister && (
          <Field
            label="Name"
            autoComplete="name"
            error={errors.name?.message}
            {...register('name')}
          />
        )}
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <Field
          label="Password"
          type="password"
          autoComplete={isRegister ? 'new-password' : 'current-password'}
          error={errors.password?.message}
          {...register('password')}
        />
        {errors.root && <p role="alert">{errors.root.message}</p>}
        <Button type="submit" className="w-full" loading={isSubmitting}>
          {isRegister ? 'Create account' : 'Sign in'}
        </Button>
      </form>
      <p className="mt-4 text-center text-muted">
        {isRegister ? 'Already registered?' : 'No account yet?'}{' '}
        <Link to={isRegister ? '/login' : '/register'} state={{ from }} className="link">
          {isRegister ? 'Sign in' : 'Create one'}
        </Link>
      </p>
    </div>
  );
}
