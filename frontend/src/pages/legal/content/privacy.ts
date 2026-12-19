import { SITE } from '@/shared/utils/site-config'
import type { LegalSection } from '../types'

export const PRIVACY_INTRO = `This policy explains what information ${SITE.name} (operated by ${SITE.company}) collects, how we use it, and the choices you have.`

export const PRIVACY_SECTIONS: LegalSection[] = [
  {
    title: 'Information we collect',
    paragraphs: [
      'When you create an account we collect your email address, your chosen time zone, an optional name, and a secure hash of your password.',
      'When you use the app we store the medication courses, dose amounts, times of day, and notes you enter, along with standard request logs used to keep the service running and secure.',
    ],
  },
  {
    title: 'How we use it',
    paragraphs: [
      'To display and deliver your medication reminders at your local hour, keep your account secure, respond to support requests, and send account emails such as verification and password reset messages.',
    ],
  },
  {
    title: 'Sharing',
    paragraphs: [
      'We do not sell your personal or health information. We share it only with infrastructure providers that help us run the service (such as hosting and email delivery), when the law requires it, or with your explicit permission.',
    ],
  },
  {
    title: 'Cookies and local storage',
    paragraphs: [
      'We use an httpOnly session cookie to keep you signed in across visits while keeping your refresh credential out of reach of page scripts. Short-lived access tokens are kept in memory only and cleared immediately when you sign out.',
    ],
  },
  {
    title: 'Data retention',
    paragraphs: [
      'We keep your information for as long as your account is active. When you ask us to delete your account, we delete your personal information and courses unless we must keep records by law.',
    ],
  },
  {
    title: 'Security',
    paragraphs: [
      'We use encrypted connections, hashed passwords, origin verification, and strict no-store cache headers on authenticated responses. No system is perfectly secure, so please use a strong, unique password.',
    ],
  },
  {
    title: 'Your rights',
    paragraphs: [
      'Depending on where you live, you may have the right to access, correct, export or delete your personal information. Contact us and we will respond promptly.',
    ],
  },
  {
    title: 'Changes to this policy',
    paragraphs: [
      'We will update this page when our practices change and let you know about material changes.',
    ],
  },
]
