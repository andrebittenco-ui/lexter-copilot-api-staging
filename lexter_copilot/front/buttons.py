def button1(
    st,
    text: str,
    url: str,
    button_name: str = "button-1",
    height: int = 36,
    width: int = 100,
    font_size: int = 16,
    color: str = "white",
    background_color: str = "#2457DB",
    background_color_hover: str = "#3b78c7",
) -> str:
    st.write(
        button_str(
            text,
            url,
            button_name=button_name,
            height=height,
            width=width,
            font_size=font_size,
            color=color,
            background_color=background_color,
            background_color_hover=background_color_hover,
        ),
        unsafe_allow_html=True,
    )


def button2(
    st,
    text: str,
    url: str,
    button_name: str = "button-2",
    height: int = 50,
    width: int = 100,
    font_size: int = 16,
    color: str = "white",
    background_color: str = "#6e6e6e",  # DarkGray
    background_color_hover: str = "#A9A9A9",  # Silver
) -> str:
    st.write(
        button_str(
            text,
            url,
            button_name=button_name,
            height=height,
            width=width,
            font_size=font_size,
            color=color,
            background_color=background_color,
            background_color_hover=background_color_hover,
        ),
        unsafe_allow_html=True,
    )


def button_str(
    text: str,
    url: str,
    button_name="custom-button",
    height: int = 36,
    width: int = 100,
    font_size: int = 16,
    color: str = "white",
    background_color: str = "#2457DB",
    background_color_hover: str = "#3b78c7",
) -> str:
    return f"""
    <style>
        .{button_name}-wrapper {{
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100%; /* Adjust as needed */
            text-decoration: none; /* Removes the underline */
        }}
        .{button_name} {{
            width: {width}%;
            height: {height}px;
            font-size: {font_size}px;
            color: {color};
            background-color: {background_color};
            border: 2px solid white;
            display: flex;
            justify-content: center;
            align-items: center;
            border-radius: 10px;
        }}

        .{button_name}:hover {{
            background-color: {background_color_hover};
        }}
    </style>

    <a target="_self" href="{url}" class="{button_name}-wrapper">
        <button class="{button_name}">{text}</button>
    </a>
    """
