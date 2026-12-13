import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';
import type { z } from 'zod';
import { api } from '@/api/endpoints';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { Field } from '@/components/ui/field';
import { useToast } from '@/components/ui/toast';
import { useAuth } from '@/lib/auth';
import { nameSchema, passwordSchema } from '@/lib/schemas';

function NameForm() {
  const { user, startSession } = useAuth();
  const toast = useToast();
  const { register, handleSubmit, formState } = useForm<z.infer<typeof nameSchema>>({
    resolver: zodResolver(nameSchema),
    defaultValues: { name: user?.name ?? '' },
  });
  return (
    <form
      noValidate
      className="card space-y-4 p-6"
      onSubmit={handleSubmit(async (values) => {
        try {
          startSession(await api.updateMe(values));
          toast('Name updated.');
        } catch (error) {
          toast((error as Error).message);
        }
      })}
    >
      <h2>Your details</h2>
      <p className="text-muted">{user?.email}</p>
      <Field
        label="Name"
        autoComplete="name"
        error={formState.errors.name?.message}
        {...register('name')}
      />
      <Button type="submit" loading={formState.isSubmitting}>
        Save name
      </Button>
    </form>
  );
}

function PasswordForm() {
  const { startSession } = useAuth();
  const toast = useToast();
  const { register, handleSubmit, reset, setError, formState } = useForm<
    z.infer<typeof passwordSchema>
  >({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: '', new_password: '' },
  });
  return (
    <form
      noValidate
      className="card space-y-4 p-6"
      onSubmit={handleSubmit(async (values) => {
        try {
          startSession(await api.updateMe(values));
          reset();
          toast('Password changed. Other devices were signed out.');
        } catch (error) {
          setError('current_password', { message: (error as Error).message });
        }
      })}
    >
      <h2>Change password</h2>
      <Field
        label="Current password"
        type="password"
        autoComplete="current-password"
        error={formState.errors.current_password?.message}
        {...register('current_password')}
      />
      <Field
        label="New password"
        type="password"
        autoComplete="new-password"
        error={formState.errors.new_password?.message}
        {...register('new_password')}
      />
      <Button type="submit" loading={formState.isSubmitting}>
        Change password
      </Button>
    </form>
  );
}

export default function Profile() {
  const { endSession } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const remove = async () => {
    try {
      await api.deleteMe(password);
      navigate('/');
      endSession();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="mx-auto max-w-xl space-y-4">
      <h1>Profile</h1>
      <NameForm />
      <PasswordForm />
      <section className="card space-y-3 p-6">
        <h2>Delete account</h2>
        <p className="text-muted">
          Your account, scan history and feedback are removed permanently.
        </p>
        <Button variant="secondary" onClick={() => setOpen(true)}>
          Delete account
        </Button>
      </section>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="Delete your account?"
        description="This cannot be undone."
      >
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            void remove();
          }}
        >
          <Field
            label="Enter your password to confirm"
            type="password"
            value={password}
            error={error}
            onChange={(e) => setPassword(e.target.value)}
          />
          <Button type="submit" disabled={!password}>
            Delete permanently
          </Button>
        </form>
      </Dialog>
    </div>
  );
}
