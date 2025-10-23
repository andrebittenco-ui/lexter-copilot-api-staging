  TicketChangeTrigger,
  TicketStatus,
} from '@shared/repositories/ticketRepository/types'
import * as mime from 'mime-types'

// Validation schemas
import { closeTicketSchema } from './validations/closeTicketSchema'
@@ -30,6 +31,11 @@ import { postMessageToChatSchema } from './validations/postMessageToChatSchema'
import { updateChatSchema } from './validations/updateChatSchema'
import { updateLeadStageSchema } from './validations/updateLeadStageSchema'
import { updateTicketSchema } from './validations/updateTicketSchema'
import { simulateRequesterMessageSchema } from './validations/simulateRequesterMessageSchema'
import { v4 as uuidV4 } from 'uuid'
import { MessageType } from '@shared/services/bsp/types'
import { UploadedMedia } from '@shared/services/messages/types'
import { documentsPipelineService } from '@shared/services/documentsPipeline'

const getMessagesByApplicantPhoneNumber = async (
  req: Request,
@@ -160,6 +166,81 @@ const postMessageToChat = async (req: Request, res: Response) => {
  }
}

const simulateRequesterMessage = async (req: Request, res: Response) => {
  try {
    const validation = simulateRequesterMessageSchema.safeParse(req.body)

    if (!validation.success) {
      return res.status(400).json({
        message: 'Invalid request',
        errors: validation.error?.errors,
      })
    }

    const { message, companyId, applicantPhoneNumber } = validation.data

    let chat = await chatsService.getChatByEndClientNumber({
      companyId,
      endClientNumber: applicantPhoneNumber,
    })

    if (!chat) {
      chat = await chatsService.createChat({
        companyId,
        endClientNumber: applicantPhoneNumber,
        chatMode: ChatMode.AI,
      })
    }

    let media: UploadedMedia | undefined = undefined
    if ('media' in message) {
      const {
        location_get_url,
        name: filename,
        location,
      } = await documentsPipelineService.getDocument({
        documentId: message.media.documentId,
        options: {
          addLocationGetUrl: true,
        },
      })
      media = {
        documentId: message.media.documentId,
        filename,
        location,
        mimeType: mime.lookup(filename) || 'application/octet-stream',
        url: location_get_url,
      }
    }

    await chat.addMessage({
      companyId,
      applicantPhoneNumber,
      from: applicantPhoneNumber,
      fromLawyer: false,
      fromAssistant: false,
      id: uuidV4(),
      to: chat.companyPhone,
      timestamp: Date.now(),
      body: message.body || '',
      uploadedMedia: media,
      isForwarded: false,
      replyToMessageId: message.replyToMessageId,
      type: message.type as MessageType,
      chatId: chat.chatId,
      statusUpdateTimestamp: {},
    })

    res.status(200).json({ message: 'Message sent' })
  } catch (error: any) {
    logger.error(`[chat controller] Error simulating requester message`, error)
    res
      .status(500)
      .json({ message: 'Error simulating requester message', error })
    sendAlert(`[chat controller] simulateRequesterMessage: ${error.message}`)
  }
}

const signChatBucketUrl = async (req: Request, res: Response) => {
  const { companyId, userId, applicantPhoneNumber, fileName } = req.body

@@ -802,6 +883,7 @@ export const chatController = {
  getMessagesByApplicantPhoneNumber,
  getMessageById,
  postMessageToChat,
  simulateRequesterMessage,
  signChatBucketUrl,
  getChatsByCompany,
  getChatsByCompanyWithParams,
 23 changes: 23 additions & 0 deletions23
src/modules/ConnectionServer/controllers/chat/validations/simulateRequesterMessageSchema.ts
Viewed
Original file line number	Diff line number	Diff line change
@@ -0,0 +1,23 @@
import { z } from 'zod'

export const simulateRequesterMessageSchema = z.object({
  companyId: z.string(),
  applicantPhoneNumber: z.string(),
  message: z.union([
    z.object({
      type: z.literal('text'),
      body: z.string(),
      isForwarded: z.boolean().optional(),
      replyToMessageId: z.string().optional(),
    }),
    z.object({
      type: z.enum(['audio', 'image', 'video', 'document']),
      body: z.string().optional(),
      isForwarded: z.boolean().optional(),
      replyToMessageId: z.string().optional(),
      media: z.object({
        documentId: z.string(),
      }),
    }),
  ]),
})
  4 changes: 4 additions & 0 deletions4
src/modules/ConnectionServer/router/chat/index.ts
Viewed
Original file line number	Diff line number	Diff line change
@@ -12,6 +12,10 @@ router.get('/messages/:messageId', chatController.getMessageById)
router.patch('/update', chatController.updateChat)
router.patch('/lead-stage', chatController.updateLeadStage)
router.post('/messages', chatController.postMessageToChat)
router.post(
  '/simulate-requester-message',
  chatController.simulateRequesterMessage,
)
router.post('/sign-url', chatController.signChatBucketUrl)
router.post('/deactivate-ai', chatController.deactivateAi)
router.post('/activate-ai', chatController.activateAi)
  4 changes: 4 additions & 0 deletions4
src/shared/services/chats/Chat/index.ts
Viewed
Original file line number	Diff line number	Diff line change
@@ -154,6 +154,10 @@ export class Chat {
    })
  }

  get companyPhone(): string {
    return this.companyPhoneNumber
  }

  get leadStage(): LeadStage | undefined {
    return this.props.leadStage
  }
