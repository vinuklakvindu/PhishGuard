import { z } from 'zod';

const password = z
  .string()
  .min(8, 'Use at least 8 characters.')
  .max(128, 'Use at most 128 characters.')
  .regex(/[A-Za-z]/, 'Include at least one letter.')
  .regex(/\d/, 'Include at least one number.');

export const scanSchema = z.object({
  url: z
    .string()
    .trim()
    .min(1, 'Enter a link to check.')
    .max(2048, 'This link is too long.')
    .refine((v) => !/\s/.test(v), 'A link cannot contain spaces.'),
});
export const loginSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
});
export const registerSchema = z.object({
  name: z.string().trim().min(1, 'Enter your name.').max(80),
  email: z.string().trim().email('Enter a valid email address.'),
  password,
});
export const nameSchema = z.object({ name: z.string().trim().min(1, 'Enter your name.').max(80) });
export const passwordSchema = z.object({
  current_password: z.string().min(1, 'Enter your current password.'),
  new_password: password,
});
