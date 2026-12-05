"""Customer emails about purchases made without an account, for each language (merged into mail_texts.T).

guest_note        the first paragraph of every email to an address that has only bought without an account: sign up
                  with this address to see what was bought. {email} the address · {link} the sign-up page.
guest_known_note  in the payment and delivery emails of an order someone placed without signing in, using the address
                  of an existing account: why the order is in the account."""

GUEST = {
    'zh-CN': {
        'guest_note': '这笔订单是免注册购买的，{email} 还没有注册 macyun 账户。用这个邮箱注册（只要一分钟），用它买的 Mac 和其他商品就会自动出现在你的账户里，连接信息和兑换码都在账户里查看。\n{link}',
        'guest_known_note': '这笔订单是在没有登录的情况下下的，填的是你的账户邮箱，所以已经放进你的账户，登录就能看到。',
    },
    'zh-TW': {
        'guest_note': '這筆訂單是免註冊購買的，{email} 還沒有註冊 macyun 帳號。用這個信箱註冊（只要一分鐘），用它購買的 Mac 和其他商品就會自動出現在你的帳號裡，連線資訊和序號都在帳號裡查看。\n{link}',
        'guest_known_note': '這筆訂單是在沒有登入的狀態下訂購的，填寫的是你的帳號信箱，所以已經放進你的帳號，登入就能看到。',
    },
    'en': {
        'guest_note': 'You bought this without an account, and {email} isn’t registered with macyun yet. Sign up with this email address (it takes about a minute) and everything bought with it shows up in your account. That’s where you’ll find your Mac’s login details and any codes you bought.\n{link}',
        'guest_known_note': 'This order was placed without signing in, using your account’s email address, so we’ve added it to your account. Sign in to see it.',
    },
    'ja': {
        'guest_note': 'このご注文はアカウントなしでご購入いただいたもので、{email} はまだ macyun に登録されていません。このメールアドレスで会員登録（約 1 分）すると、このアドレスでご購入いただいた Mac やその他の商品がアカウントに自動で表示されます。接続情報やコードもアカウントでご確認いただけます。\n{link}',
        'guest_known_note': 'このご注文はログインせずに、お客様のアカウントのメールアドレスでご購入いただいたため、アカウントに追加しました。ログインしてご確認ください。',
    },
    'ko': {
        'guest_note': '회원가입 없이 구매하신 주문이며, {email}은(는) 아직 macyun에 가입되어 있지 않습니다. 이 이메일 주소로 가입하시면(약 1분 소요) 이 주소로 구매하신 Mac과 다른 상품이 계정에 자동으로 표시되며, 접속 정보와 코드도 계정에서 확인하실 수 있습니다.\n{link}',
        'guest_known_note': '로그인하지 않은 상태에서 회원님 계정의 이메일 주소로 주문하셔서 이 주문을 회원님 계정에 추가했습니다. 로그인하시면 확인하실 수 있습니다.',
    },
    'es': {
        'guest_note': 'Compraste sin cuenta y {email} todavía no está registrado en macyun. Regístrate con este correo (te llevará un minuto) y todo lo que compraste con él aparecerá en tu cuenta. Allí encontrarás los datos de acceso a tu Mac y los códigos que hayas comprado.\n{link}',
        'guest_known_note': 'Este pedido se hizo sin iniciar sesión, con el correo de tu cuenta, así que lo hemos añadido a tu cuenta. Inicia sesión para verlo.',
    },
    'pt': {
        'guest_note': 'Você comprou sem conta, e {email} ainda não está cadastrado na macyun. Cadastre-se com este e-mail (leva um minuto) e tudo o que você comprou com ele vai aparecer na sua conta. É lá que ficam os dados de acesso do seu Mac e os códigos que você comprou.\n{link}',
        'guest_known_note': 'Este pedido foi feito sem login, com o e-mail da sua conta, então o adicionamos à sua conta. Entre para vê-lo.',
    },
    'fr': {
        'guest_note': 'Vous avez acheté sans compte, et {email} n’est pas encore inscrit sur macyun. Créez un compte avec cette adresse (cela prend une minute) : tout ce que vous avez acheté avec elle apparaîtra dans votre compte. Vous y trouverez les informations de connexion de votre Mac et les codes que vous avez achetés.\n{link}',
        'guest_known_note': 'Cette commande a été passée sans connexion, avec l’adresse e-mail de votre compte : nous l’avons donc ajoutée à votre compte. Connectez-vous pour la voir.',
    },
    'de': {
        'guest_note': 'Du hast ohne Konto gekauft, und {email} ist noch nicht bei macyun registriert. Registriere dich mit dieser E-Mail-Adresse (dauert etwa eine Minute), dann erscheint alles, was du damit gekauft hast, in deinem Konto. Dort findest du die Zugangsdaten deines Mac und alle Codes, die du gekauft hast.\n{link}',
        'guest_known_note': 'Diese Bestellung wurde ohne Anmeldung mit der E-Mail-Adresse deines Kontos aufgegeben. Deshalb haben wir sie deinem Konto hinzugefügt. Melde dich an, um sie zu sehen.',
    },
    'ru': {
        'guest_note': 'Вы оформили покупку без аккаунта, а адрес {email} ещё не зарегистрирован в macyun. Зарегистрируйтесь с этим адресом (это займёт минуту), и всё, что вы на него купили, появится в вашем аккаунте. Там же вы найдёте данные для подключения к Mac и купленные коды.\n{link}',
        'guest_known_note': 'Этот заказ оформлен без входа в аккаунт, но с адресом вашего аккаунта, поэтому мы добавили его в ваш аккаунт. Войдите, чтобы его увидеть.',
    },
}
