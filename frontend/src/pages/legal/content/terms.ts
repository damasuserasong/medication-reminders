import { SITE } from '@/shared/utils/site-config'
import type { LegalSection } from '../types'

export const TERMS_INTRO = `These terms govern your use of ${SITE.name}, operated by ${SITE.company}. By creating an account or using the service, you agree to them.`

export const TERMS_SECTIONS: LegalSection[] = [
  {
    title: 'Not medical advice',
    paragraphs: [
      `${SITE.name} repeats the schedule you write down. It does not provide medical advice, check drug interactions, calculate dosages, or advise on missed doses. Always follow the instructions of your prescribing clinician or pharmacist.`,
    ],
  },
  {
    title: 'Using the service',
    paragraphs: [
      `You may use ${SITE.name} only in line with these terms and applicable law. You must be old enough to form a binding contract where you live.`,
    ],
  },
  {
    title: 'Your account',
    paragraphs: [
      'You are responsible for your account and for keeping your password secure. Tell us right away if you suspect someone else has access to it.',
      'The information you give us when you sign up, including your time zone, must be accurate and kept up to date so reminders arrive at the right local hour.',
    ],
  },
  {
    title: 'Acceptable use',
    paragraphs: [
      'Do not misuse the service. That includes trying to access it in ways we do not provide, interfering with other users, probing for vulnerabilities without permission, or using it to break the law or infringe the rights of others.',
    ],
  },
  {
    title: 'Your content',
    paragraphs: [
      `You keep ownership of the schedules and notes you record. You grant ${SITE.company} the permission needed to store, process and display that content so the service can work for you.`,
    ],
  },
  {
    title: 'Suspension and termination',
    paragraphs: [
      'You can stop using the service at any time. We may suspend or close accounts that break these terms or put the service or other users at risk.',
    ],
  },
  {
    title: 'Disclaimers',
    paragraphs: [
      'The service is provided "as is", without warranties of any kind, to the extent the law allows. We work to keep it available and accurate but cannot promise it will be uninterrupted or error-free.',
    ],
  },
  {
    title: 'Limitation of liability',
    paragraphs: [
      `To the extent the law allows, ${SITE.company} is not liable for indirect, incidental or consequential losses arising from your use of ${SITE.name}.`,
    ],
  },
  {
    title: 'Changes to these terms',
    paragraphs: [
      'We may update these terms as the service changes. When we make material changes we will let you know, and the date at the top of this page will change.',
    ],
  },
]
