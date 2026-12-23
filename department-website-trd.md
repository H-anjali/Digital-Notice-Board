# Department Website — Technical Requirements Document

**Status:** Draft for technical review; decisions recorded on December 21, 2026  
**Related document:** [Product Requirements Document](department-website-prd.md)  
**Last updated:** December 21, 2026

## 1. Purpose

Describe the technical behavior and system components needed to implement the agreed PRD. This is an initial draft. Items marked **TBD** require an engineering or department decision before implementation.

## 2. Scope

The system must provide a responsive website usable on desktop and mobile browsers for students, faculty, and the HOD. It supports four post areas—Attendance, Exam Information, Opportunities, and Announcements—and a Notifications area.

The website supports text, links, files, and images in posts. Post content is flexible; attendance details are entered as free text. Each new post creates an in-website notification that remains available later.

## 3. Proposed system design

```mermaid
flowchart LR
    A[Responsive website] --> C[Backend API]
    C --> D[(Relational database)]
    C --> E[File and image storage]
    G[Firebase Authentication] --> C
```

The responsive website uses Firebase Authentication for sign-in and a backend API for role checks, posts, attachments, and notification history. The backend stores post and notification records and stores uploaded files separately.

### Candidate technology setups

Option C is the preferred direction. Options A and B are alternatives for the engineering team to consider if a technical constraint makes Option C unsuitable.

| Option | Website | Backend and data | Best fit |
|---|---|---|---|
| **A. Managed Firebase setup** | React website | Firebase Authentication, Cloud Firestore, Cloud Storage, Cloud Functions | Fewest services to operate, but uses Firebase for website data as well as sign-in. |
| **B. Separate API and database** | React website | Firebase Authentication; FastAPI or Node.js API; PostgreSQL; private cloud file storage | Better separation and relational data model, with more deployment and maintenance work. |
| **C. React website with Python backend (preferred direction)** | React website | Python FastAPI API; Firebase Authentication; PostgreSQL; private cloud file storage | Matches the selected React website direction while using Python on the backend. |

A React website provides a responsive browser experience on desktop and mobile devices. Browser push notifications are outside the initial scope; notification history is available within the website.

The preferred direction is now **Option C: React website + Python FastAPI + PostgreSQL + private cloud file storage + Firebase Authentication**. The Firebase Admin Python SDK supports Firebase Authentication administration ([Firebase Admin SDK](https://firebase.google.com/docs/admin/setup)); FastAPI is a Python framework for building APIs ([FastAPI documentation](https://fastapi.tiangolo.com/)). The college should still confirm hosting, billing, and data-location requirements.

Option A remains an alternative. It uses a Firebase database (Cloud Firestore); Firebase Authentication by itself is only the account sign-in service and is not a database.

## 4. Functional technical requirements

### 4.1 Sign-in and roles

**Proposed approach:** Use Firebase Authentication with email and password for the first version. Users register with their college email address, verify that address, and create a password for the website. Because the college has no sign-in system, this password would be for this website; users must not be asked to enter their existing college email password. Firebase Authentication supports account verification and password-reset emails ([official documentation](https://firebase.google.com/docs/auth/customize-auth-emails)).

- The college has no existing sign-in system, so the website will use a managed authentication provider rather than building and storing passwords itself.
- The agreed roles are `student`, `faculty`, and `hod`; lecturer accounts use the `faculty` role.
- After email verification, the backend automatically assigns a role using these rules, in order:
  1. Exact address `hodcseds@rgmcet.edu.in` → `hod`.
  2. Other addresses at `@rgmcet.edu.in` whose local part begins with the student's numeric roll number → `student`.
  3. Other valid name-based college addresses at `@rgmcet.edu.in` → `faculty`.
- The HOD account needs no setup step. The address in rule 1 becomes `hod` on its first verified sign-in.
- An account assigned `faculty` starts in the `pending` state. It can view posts but cannot create, edit, or delete. The HOD approves the account, and the backend records the approver and the time. Only an `active` faculty account can post.
- Users cannot choose or change their own role. An address that does not match an approved pattern must not receive department access; the website should show an account-support message. Either the HOD or College IT can review an account issue.
- The role check must run on the backend after email verification. Do not rely only on a role displayed by the website.
- Users self-register with their college email and a website password, then verify the email address. After verification, the backend automatically assigns the role from the email pattern above. Addresses that do not match an approved pattern are denied access.
- The backend is the authority for role assignment and authorization. Every protected API request must be authenticated and checked against the assigned role and, for post changes, post ownership.
- The initial HOD account comes from role rule 1, so no manual setup step is needed. Any later role change must be restricted to an authorized administrator and recorded.
- The website must use the authentication provider's supported web SDK and protect session tokens using the provider's recommended browser session controls.
- Firebase custom claims are one possible way to pass a role to backend services, but the server must validate the signed token and must not trust a role value supplied directly by the app ([Firebase role-based access guidance](https://firebase.google.com/docs/auth/admin/custom-claims)).

**Approval status:** College IT has approved Firebase Authentication for website sign-in. Option A's Firebase database and file storage services are not selected; Option C uses PostgreSQL and private file storage.

### 4.2 Authorization

| Operation | Student | Faculty (pending) | Faculty (active) | HOD |
|---|---:|---:|---:|---:|
| View posts and notifications | Yes | Yes | Yes | Yes |
| Create a post | No | No | Yes | Yes |
| Edit or delete own post | No | No | Yes | Yes |
| Edit or delete a faculty member's post | No | No | No | Yes |
| Approve a waiting faculty account | No | No | No | Yes |

The backend must check the user's role, the faculty status, and post ownership on every create, edit, or delete request.

### 4.3 Posts

- A post has an identifier, area, author, content, creation time, and last-updated time.
- Supported areas are Attendance, Exam Information, Opportunities, and Announcements.
- Post content may include text, links, files, and images. Each file may be up to 10 MB; allowed types are PDF, DOCX, JPG/JPEG, and PNG. Executable files and archives are rejected.
- Attendance remains free text; the system does not require separate date, class, or absence-count fields in this version.
- Successful post creation returns a post identifier and confirmation to the author.
- If publishing fails, the website gives the author a retry action. The implementation should avoid creating duplicate posts if a retry follows a request that succeeded but whose response was lost.
- Edited posts retain their identity and show an updated timestamp. Edits do not send another student notification.
- Deleted posts no longer appear in student feeds. Deletion is a soft delete: the record stays, with a deleted marker, the deleting user, and the time, so the history can be audited. Deletions do not send another student notification.
- Attendance and Exam Information posts are removed six months after creation, together with their files. The record is then marked expired and leaves all feeds.

### 4.4 Attachments

- The website allows files and images to be attached to posts.
- The website and backend both enforce the 10 MB per-file limit. The backend is authoritative.
- The website shows a clear error when a file is too large or an upload fails.
- Files are stored separately from post records in private online storage; the post stores attachment metadata and a storage reference.
- Allowed file types are PDF, DOCX, JPG/JPEG, and PNG. Executable files and archives are not allowed.
- Attachments are removed automatically six months after upload, in all four areas.
- In Attendance and Exam Information, the post is removed at the same time. It leaves all feeds and is marked expired.
- In Opportunities and Announcements, the post text remains, and the expired attachment is clearly marked unavailable.
- The implementation must ensure expired attachments are also removed from backups according to the backup rotation policy.

### 4.5 Notifications

- Publishing a post in any supported area creates a notification for students in the website.
- Past website notifications remain available to students.
- Students cannot disable notifications by post area.
- A notification should identify the post area and provide a route to open the related post.
- The website notification record remains available as the source of notification history.
- Edits and deletions do not generate new student notifications.

## 5. Initial API responsibilities

Exact URL paths and request schemas will be designed during implementation. The backend must provide equivalent operations for:

| Operation | Purpose |
|---|---|
| Sign in / validate session | Authenticate a college account and obtain its role |
| List posts | Return posts by area, newest first, with pagination |
| Create post | Create a post and initiate notifications |
| Edit post | Update a post when the role and ownership rules allow it |
| Delete post | Delete or hide a post when authorization allows it |
| Upload attachment | Validate and store an allowed file or image |
| List notifications | Return the signed-in student's notification history |


All protected operations require an authenticated session. The server must return clear authorization, validation, and transient error responses so the website can show useful messages and offer retry where appropriate.

## 6. Data entities

Initial logical entities:

- **User:** college identity reference, assigned role, faculty approval status (`pending` or `active`), approver, and approval time.
- **Post:** author, area, content, timestamps, status (published, deleted, or expired), and expiry time.
- **Attachment:** post reference, storage reference, file name, content type, size, upload status, and expiry time.
- **Notification:** student recipient, post reference, creation time, and read state.

The physical schema, retention periods, and whether deletion uses a soft-delete record are **TBD**.

## 7. Security and privacy requirements

- Use encrypted connections between browsers and backend services.
- Enforce authorization on the server for every protected operation.
- Do not expose private storage credentials or unrestricted attachment storage paths in the website.
- Store only the account information needed to authenticate users and assign roles.
- Define data retention, backups, audit logging, and attachment access rules before production deployment.
- Security standards, hosting region, and privacy review requirements are **TBD** with the college.

## 8. Environments and rollout

- Provide separate development, test, and production environments.
- QA must be able to use test accounts for all three roles.
- Plan capacity for approximately 200 registered users across all roles. Peak simultaneous usage has not been specified.
- The first release is a limited pilot: two weeks with the HOD, five faculty members, and about 30 students. Suggested exit criteria: core role and posting flows pass, no critical or high-severity defects remain, and website notification creation and history are confirmed during the pilot.
- Production access should be enabled for the wider audience only after the pilot is reviewed.

## 9. Open technical decisions

| Decision | Owner to confirm | Notes |
|---|---|---|
| Backend hosting and file-storage provider/location | College IT / Engineering | **Open.** Confirm approved hosting, data location, and private attachment storage. The design stays neutral about the provider until this is settled. |
| Who reviews a blocked account | Department | Unmatched accounts are blocked; confirm whether the HOD or College IT reviews them. |
| Backup cleanup | Engineering / College IT | Ensure the six-month attachment deletion policy is respected by backup rotation |
| File upload security | Engineering / College IT | Enforce the 10 MB limit and the file-type allowlist; define attachment access controls |
| Pilot exit criteria | Department / Engineering | Confirm success criteria and who signs off after the agreed two-week pilot |
| Accessibility checks | Engineering / QA | Test screen readers, keyboard navigation, and text scaling in supported browsers |
| Data retention and audit rules | College IT / Department | Set rules for keeping post and account history before production |

## 10. Decisions recorded on December 21, 2026

| Topic | Decision | Effect on the build |
|---|---|---|
| Faculty rights | The HOD approves each faculty account before it can post | The user table needs a status, an approver, and an approval time. One HOD approval action and one small admin screen are needed. |
| Deleted posts | Soft delete, kept for audit | The delete action sets a status. It does not remove the row. |
| Attachment expiry | All files are removed after six months. Attendance and Exam Information posts are removed too. Opportunities and Announcements posts stay, with the file marked unavailable | One scheduled job removes the files. The post rule differs by area. |
| First HOD account | Created from the HOD address on first sign-in | No manual setup step. The backend writes the account record. |
| Technical setup | Option C stays | React website, FastAPI, PostgreSQL, Firebase Authentication, and private file storage. |
| Browser support | Current major desktop and mobile browsers | Confirm the supported browser/version policy before release. |
| Server and storage location | Still open | Phase 1 stays neutral about the provider. Storage is reached through one internal interface, so the provider can be chosen later without a rewrite. |

## 11. TRD readiness

This draft is ready for implementation planning. The decisions in Section 10 close the earlier open items. Two items still block production, not the start of development: the hosting and storage location, and the data retention rules. The plan in Section 10 keeps storage behind one interface so the provider choice can arrive late.
