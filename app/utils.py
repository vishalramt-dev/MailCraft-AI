import re


def clean_text(text):

    # Remove HTML tags
    text = re.sub(r'<[^>]*?>', ' ', text)

    # Remove URLs
    text = re.sub(
        r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
        ' ',
        text
    )

    # Remove unwanted characters, but keep ones used in skills (C++, C#, Node.js, 3+)
    text = re.sub(r'[^\w\s+#.,:;/&()%-]', ' ', text)

    # Remove extra whitespace
    text = ' '.join(text.split())

    return text