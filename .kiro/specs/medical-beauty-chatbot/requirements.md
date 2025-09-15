# Requirements Document

## Introduction

This document outlines the requirements for developing an intelligent medical beauty consultation chatbot system based on the existing prompt structure in `create_txt/responxcx.py`. The system will serve as a professional medical beauty consultant for Beijing Meiduo Medical Beauty Clinic, responding to customer inquiries in WeChat groups with personalized, conversational responses about the "定格时光 · 透亮一夏" (Freeze Time · Bright Summer) anti-aging and whitening special event.

## Requirements

### Requirement 1: OpenRouter API Integration and Response Generation

**User Story:** As a medical beauty clinic, I want an AI chatbot that uses OpenRouter's Claude Sonnet 4 model to generate professional responses, so that customers receive high-quality, contextual guidance about our treatments.

#### Acceptance Criteria

1. WHEN the system receives a user query THEN it SHALL send a properly formatted request to OpenRouter API with the complete prompt structure
2. WHEN calling the API THEN it SHALL use the model "anthropic/claude-sonnet-4" with appropriate headers and authentication
3. WHEN generating responses THEN the system SHALL use conversational, oral language style avoiding overly formal medical terminology
4. WHEN responding THEN the system SHALL maintain an encouraging and positive tone
5. WHEN formatting responses THEN the system SHALL return content as a JSON array with appropriate line breaks for readability
6. WHEN each response segment is created THEN it SHALL not exceed 50 characters per paragraph

### Requirement 2: Structured Prompt and Context Management

**User Story:** As a clinic administrator, I want the chatbot to incorporate comprehensive activity information, product details, and user context into every response, so that customers receive accurate and personalized information.

#### Acceptance Criteria

1. WHEN generating responses THEN the system SHALL include the complete role definition as a professional medical beauty consultant
2. WHEN processing requests THEN the system SHALL incorporate current activity information including clinic details, event theme, and rules
3. WHEN referencing products THEN the system SHALL use only the 13 specific products listed in the activity with exact pricing
4. WHEN discussing clinic information THEN the system SHALL provide the correct Beijing address (海淀区花园东路31号) and phone number (18601088772)
5. WHEN considering context THEN the system SHALL factor in seasonal information (July, summer, 七夕节) and location (Beijing)
6. WHEN responding THEN the system SHALL incorporate user profile data including clicked products and chat history

### Requirement 3: Specialized Response Patterns and User Engagement

**User Story:** As a customer, I want the chatbot to understand my specific interests and provide engaging follow-up questions, so that I receive personalized guidance and stay engaged in the conversation.

#### Acceptance Criteria

1. WHEN users ask comparison questions THEN the system SHALL highlight advantages of products available in current activities
2. WHEN users express concerns or worries THEN the system SHALL provide empathetic responses ("我完全理解您的想法") before addressing the question
3. WHEN users give short affirmative responses (好的, 哦哦, ok) THEN the system SHALL provide追问 (follow-up questions) with specific patterns
4. WHEN generating follow-up questions THEN the system SHALL use templates like confirming needs, showing cases, relieving concerns, highlighting time limits, providing professional guidance, or creating scenarios
5. WHEN creating scenario-based follow-ups THEN the system SHALL reference 七夕节 and summer season for emotional connection
6. WHEN users show interest in specific products (like 黑金超光子) THEN the system SHALL incorporate this into the user profile context

### Requirement 4: Knowledge Base Integration and Product Expertise

**User Story:** As a medical beauty consultant, I want the chatbot to access comprehensive product knowledge about Fansiber and other treatments, so that customers receive accurate information about effects and ingredients.

#### Acceptance Criteria

1. WHEN users ask about Fansiber (范思柏) THEN the system SHALL explain it's from 华熙生物 with 透明质酸 and 微交联玻尿酸 ingredients
2. WHEN discussing Fansiber whitening effects THEN the system SHALL explain the principle of hydration accelerating melanin metabolism
3. WHEN users ask about product effects THEN the system SHALL reference specific benefits: 平滑细纹、紧致提升、隐匿毛孔、增强皮肤屏障、补水润泽
4. WHEN explaining single treatment effects THEN the system SHALL positively indicate "做一次有一次的效果" while recommending consultation
5. WHEN users inquire about product authenticity THEN the system SHALL reference "假一赔十、正品保障、随时可退、不限购" guarantees

### Requirement 5: Common Q&A and Operational Information

**User Story:** As a customer service manager, I want the chatbot to handle common operational questions accurately, so that customers receive consistent information about booking, refunds, and clinic operations.

#### Acceptance Criteria

1. WHEN users ask about appointment booking THEN the system SHALL provide phone number 18501114480 and mention advance booking 1-3 days
2. WHEN users ask about refund policy THEN the system SHALL respond "未使用无理由退款"
3. WHEN users ask about redemption THEN the system SHALL respond "线上订单90天内核销"
4. WHEN users ask about operating hours THEN the system SHALL respond "9：00-20：00（最晚预约时间18：30）"
5. WHEN referencing conversation history THEN the system SHALL incorporate previous exchanges like the Fansiber explanation example

### Requirement 6: Response Restrictions and Compliance

**User Story:** As a clinic owner, I want the chatbot to follow strict guidelines about what it can and cannot mention, so that our brand reputation is maintained and legal compliance is ensured.

#### Acceptance Criteria

1. WHEN generating any response THEN the system SHALL NOT suggest contacting customer service
2. WHEN discussing promotions THEN the system SHALL NOT mention benefits not explicitly listed in activity information
3. WHEN users ask about gifts or bonuses THEN the system SHALL NOT invent promotions not in the activity data
4. WHEN providing responses THEN the system SHALL NOT output tool calling information or thinking processes
5. WHEN discussing purchase quantities THEN the system SHALL strictly follow activity rules and "不限购" specifications

### Requirement 7: JSON Response Format and Structure

**User Story:** As a system integrator, I want the chatbot to return responses in a specific JSON array format, so that the frontend can properly display the conversational responses.

#### Acceptance Criteria

1. WHEN generating responses THEN the system SHALL return content as a JSON array format only
2. WHEN formatting JSON responses THEN each array element SHALL represent a separate paragraph or thought
3. WHEN structuring responses THEN the system SHALL follow the example format with multiple JSON array elements
4. WHEN creating response segments THEN each segment SHALL be conversational and build upon the previous segment
5. WHEN ending responses THEN the system SHALL often include an engaging question to continue the conversation

### Requirement 8: Image Processing and Multi-modal Input

**User Story:** As a customer, I want to be able to send images along with text questions, so that I can get visual consultation about my skin concerns.

#### Acceptance Criteria

1. WHEN users send image URLs THEN the system SHALL process them using the OpenRouter API's image_url format
2. WHEN handling image content THEN the system SHALL combine visual analysis with text-based consultation
3. WHEN processing multi-modal input THEN the system SHALL maintain the same response format and tone
4. WHEN analyzing images THEN the system SHALL provide professional medical beauty advice based on visual content
5. WHEN responding to image queries THEN the system SHALL reference relevant products from the current activity