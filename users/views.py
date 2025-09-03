# users/views.py
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import login, logout
from .serializers import (
    UserRegistrationSerializer, 
    UserLoginSerializer, 
    UserProfileSerializer
)
from .models import User


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register(request):
    """
    User registration endpoint.
    Creates new user account and returns user data with auth token.
    
    POST /api/auth/register/
    {
        "username": "newuser",
        "email": "user@example.com", 
        "password": "securepassword123",
        "password_confirm": "securepassword123",
        "first_name": "John",
        "last_name": "Doe"
    }
    """
    serializer = UserRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        # Create user
        user = serializer.save()
        
        # Create authentication token
        token, created = Token.objects.get_or_create(user=user)
        
        # Return user data with token
        user_data = UserProfileSerializer(user).data
        
        return Response({
            'message': 'User registered successfully',
            'user': user_data,
            'token': token.key
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_user(request):
    """
    User login endpoint.
    Authenticates user and returns auth token.
    
    POST /api/auth/login/
    {
        "username": "existinguser",
        "password": "userpassword"
    }
    """
    serializer = UserLoginSerializer(
        data=request.data,
        context={'request': request}
    )
    
    if serializer.is_valid():
        user = serializer.validated_data['user']
        
        # Create or get authentication token
        token, created = Token.objects.get_or_create(user=user)
        
        # Login user (creates session)
        login(request, user)
        
        # Return user data with token
        user_data = UserProfileSerializer(user).data
        
        return Response({
            'message': 'Login successful',
            'user': user_data,
            'token': token.key
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_user(request):
    """
    User logout endpoint.
    Deletes user's auth token and logs out.
    
    POST /api/auth/logout/
    Headers: Authorization: Token your-token-here
    """
    try:
        # Delete the user's token
        request.user.auth_token.delete()
    except:
        pass  # Token doesn't exist, that's fine
    
    # Logout user (clear session)
    logout(request)
    
    return Response({
        'message': 'Successfully logged out'
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def profile(request):
    """
    Get current user's profile information.
    
    GET /api/auth/profile/
    Headers: Authorization: Token your-token-here
    """
    serializer = UserProfileSerializer(request.user)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_profile(request):
    """
    Update current user's profile information.
    
    PUT/PATCH /api/auth/profile/
    {
        "first_name": "Updated Name",
        "last_name": "Updated Last",
        "email": "newemail@example.com"
    }
    """
    serializer = UserProfileSerializer(
        request.user,
        data=request.data,
        partial=request.method == 'PATCH'
    )
    
    if serializer.is_valid():
        serializer.save()
        return Response({
            'message': 'Profile updated successfully',
            'user': serializer.data
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)