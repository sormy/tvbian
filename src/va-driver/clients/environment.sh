# what the user manager's generator gives a session, for a login shell
tvb_va_environment=$(@GENERATOR@)
[ -z "$tvb_va_environment" ] || export $tvb_va_environment
unset tvb_va_environment
